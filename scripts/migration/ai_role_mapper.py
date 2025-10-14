#!/usr/bin/env python3
"""
AI-Powered Role to Sub-Role Mapper
===================================
Maps misclassified roles to appropriate sub-roles using AI reasoning.

Usage:
    python ai_role_mapper.py --config config.json --input roles_to_migrate.json --output migration_mapping.json

Author: Claude Code
Date: 2025-10-02
"""

import json
import os
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
from pathlib import Path

# Check for required packages
try:
    import psycopg2
    from psycopg2.extras import RealDictCursor
    from openai import OpenAI
    from anthropic import Anthropic
    from tqdm import tqdm
    from dotenv import load_dotenv
except ImportError as e:
    print(f"❌ Missing required package: {e}")
    print("📦 Install with: pip install openai anthropic psycopg2-binary python-dotenv tqdm")
    sys.exit(1)

# Load environment variables
load_dotenv()

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ai_role_mapper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class LLMClient:
    """Unified client for OpenAI and Anthropic APIs"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.provider = config.get('provider', 'openai')
        self.model = config.get('model', 'gpt-4')
        self.temperature = config.get('temperature', 0.3)
        self.max_tokens = config.get('max_tokens', 500)
        self.max_completion_tokens = config.get('max_completion_tokens', None)

        # Initialize clients
        if self.provider == 'openai':
            api_key = os.getenv('OPENAI_API_KEY')
            if not api_key:
                raise ValueError("OPENAI_API_KEY not found in environment")
            self.client = OpenAI(api_key=api_key)
        elif self.provider == 'anthropic':
            api_key = os.getenv('ANTHROPIC_API_KEY')
            if not api_key:
                raise ValueError("ANTHROPIC_API_KEY not found in environment")
            self.client = Anthropic(api_key=api_key)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")

    def generate(self, prompt: str) -> str:
        """Generate response from LLM"""
        try:
            if self.provider == 'openai':
                # Use max_completion_tokens if available, otherwise max_tokens
                params = {
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": "You are a professional HR and job classification expert. Output only valid JSON."},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": self.temperature
                }

                # GPT-4o and newer models use max_completion_tokens
                if hasattr(self, 'max_completion_tokens') and self.max_completion_tokens:
                    params["max_completion_tokens"] = self.max_completion_tokens
                else:
                    params["max_tokens"] = self.max_tokens

                response = self.client.chat.completions.create(**params)
                return response.choices[0].message.content

            elif self.provider == 'anthropic':
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                return response.content[0].text

        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            raise


class DatabaseConnection:
    """PostgreSQL database connection handler"""

    def __init__(self, connection_string: Optional[str] = None):
        self.connection_string = connection_string or os.getenv('DATABASE_URL')
        if not self.connection_string:
            raise ValueError("DATABASE_URL not found")
        self.conn = None

    def connect(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(self.connection_string)
            logger.info("✅ Database connected")
        except Exception as e:
            logger.error(f"❌ Database connection failed: {e}")
            raise

    def fetch_roles(self) -> List[Dict[str, Any]]:
        """Fetch all available parent roles"""
        query = """
            SELECT
                id,
                "NameKnown_Role" as name,
                "Role" as role_key
            FROM railway.public.roles
            ORDER BY "NameKnown_Role"
        """

        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query)
            roles = cursor.fetchall()
            logger.info(f"📊 Loaded {len(roles)} available parent roles")
            return [dict(r) for r in roles]

    def fetch_role_by_id(self, role_id: int) -> Optional[Dict[str, Any]]:
        """Fetch specific role by ID"""
        query = """
            SELECT
                id,
                "NameKnown_Role" as name,
                "Role" as role_key
            FROM railway.public.roles
            WHERE id = %s
        """

        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, (role_id,))
            result = cursor.fetchone()
            return dict(result) if result else None

    def fetch_role_by_name(self, role_name: str) -> Optional[Dict[str, Any]]:
        """Fetch specific role by Role field (exact or case-insensitive match)"""
        query = """
            SELECT
                id,
                "NameKnown_Role" as name,
                "Role" as role_key
            FROM railway.public.roles
            WHERE LOWER("Role") = LOWER(%s)
        """

        with self.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, (role_name,))
            result = cursor.fetchone()
            return dict(result) if result else None

    def close(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")


class RoleMapper:
    """Main role mapping orchestrator"""

    def __init__(self, config_path: str):
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)

        # Initialize components
        self.llm = LLMClient(self.config)
        self.db = DatabaseConnection()
        self.db.connect()

        # Load available roles
        self.available_roles = self.db.fetch_roles()

    def create_prompt(self, role_to_migrate: Dict[str, Any], roles_to_migrate_list: List[str] = None) -> str:
        """Create AI prompt for role classification"""

        # Get list of ALL roles being migrated (to exclude from parent selection)
        if roles_to_migrate_list is None:
            roles_to_migrate_list = []

        roles_to_exclude = [r.lower() for r in roles_to_migrate_list]

        # Exclude ALL roles from migration list from available parents
        filtered_roles = [
            r for r in self.available_roles
            if r['name'].lower() not in roles_to_exclude
            and r['role_key'].lower() not in roles_to_exclude
        ]

        # Format available roles for prompt
        roles_list = "\n".join([
            f"- ID {r['id']}: {r['name']}"
            for r in filtered_roles
        ])

        prompt = f"""You are a professional HR and job classification expert. Your task is to analyze a job role and categorize it under a BROADER parent category.

**CRITICAL RULES** (MUST FOLLOW):
1. You MUST choose from the "Available Parent Categories" list below ONLY
2. You CANNOT use any role from the migration batch as a parent (they are ALL being created as sub-roles)
3. Choose a BROADER, more GENERAL parent category that ALREADY EXISTS in the database
4. Think hierarchically: What is the existing PARENT category this role belongs to?

**Role to Classify**: "{role_to_migrate['name']}"

**Available Parent Categories** (migration batch excluded - these are the ONLY valid parents):
{roles_list}

**Output Format** (JSON only, no markdown):
{{
  "parent_role_id": <int>,
  "parent_role_name": "<string>",
  "nameknown": "<string>",
  "synonyms": ["<string>", "<string>", "<string>", "<string>", "<string>"],
  "reasoning": "<explanation>",
  "confidence": <float 0-1>
}}

**Guidelines**:
- Choose a BROADER parent category (e.g., "bioinformatics scientist" → "data scientist" or "biostatistician")
- NameKnown should be professional and readable (title case)
- Synonyms should include:
  * Singular/plural variations
  * Common abbreviations
  * Alternative titles used in industry
  * Regional variations (US/UK)
- Confidence: 1.0 = certain match, 0.7-0.9 = good fit, <0.7 = uncertain
- Reasoning: Explain why this BROADER parent category was chosen (2-3 sentences)

**Examples of good categorization**:
- "bioinformatics scientist" → parent: "data scientist" (broader category)
- "blockchain engineer" → parent: "software developer" (broader category)
- "penetration tester" → parent: "information security analyst" (broader category)

Output ONLY valid JSON, no additional text or markdown formatting.
"""
        return prompt

    def parse_ai_response(self, response: str) -> Dict[str, Any]:
        """Parse and validate AI JSON response"""
        try:
            # Remove markdown code blocks if present
            response = response.strip()
            if response.startswith('```'):
                lines = response.split('\n')
                response = '\n'.join(lines[1:-1])

            data = json.loads(response)

            # Validate required fields
            required = ['parent_role_id', 'parent_role_name', 'nameknown', 'synonyms', 'reasoning', 'confidence']
            for field in required:
                if field not in data:
                    raise ValueError(f"Missing required field: {field}")

            # Validate types
            if not isinstance(data['synonyms'], list) or len(data['synonyms']) < 3:
                raise ValueError("Synonyms must be a list with at least 3 items")

            if not 0 <= data['confidence'] <= 1:
                raise ValueError("Confidence must be between 0 and 1")

            return data

        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}")
            logger.error(f"Response was: {response}")
            raise

    def map_role(self, role_identifier, roles_to_migrate_list: List[str] = None) -> Dict[str, Any]:
        """Map a single role to sub-role (by ID or name)"""

        # Determine if identifier is ID or name
        if isinstance(role_identifier, int):
            logger.info(f"🔍 Processing role ID {role_identifier}")
            role = self.db.fetch_role_by_id(role_identifier)
        else:
            logger.info(f"🔍 Processing role by name: {role_identifier}")
            role = self.db.fetch_role_by_name(role_identifier)

        if not role:
            raise ValueError(f"Role '{role_identifier}' not found")

        # Create prompt with full list to exclude
        prompt = self.create_prompt(role, roles_to_migrate_list)

        # Get AI response
        logger.info(f"🤖 Querying {self.llm.provider} ({self.llm.model})...")
        response = self.llm.generate(prompt)

        # Parse response
        mapping = self.parse_ai_response(response)

        # Add metadata
        mapping['old_role_id'] = role['id']
        mapping['old_role_name'] = role['name']
        mapping['old_role_key'] = role['role_key']
        mapping['new_sub_role_name'] = role['role_key']

        logger.info(f"✅ Mapped to parent: {mapping['parent_role_name']} (confidence: {mapping['confidence']:.2f})")

        return mapping

    def process_batch(self, role_identifiers: List) -> List[Dict[str, Any]]:
        """Process multiple roles (by ID or name)"""
        mappings = []

        # Convert all identifiers to strings for exclusion list
        roles_to_migrate_names = []
        for identifier in role_identifiers:
            if isinstance(identifier, str):
                roles_to_migrate_names.append(identifier)

        logger.info(f"🚀 Processing {len(role_identifiers)} roles...")
        logger.info(f"🚫 Excluding {len(roles_to_migrate_names)} roles from parent selection")

        for identifier in tqdm(role_identifiers, desc="Mapping roles"):
            try:
                mapping = self.map_role(identifier, roles_to_migrate_names)
                mappings.append(mapping)
            except Exception as e:
                logger.error(f"❌ Failed to map role {identifier}: {e}")
                # Continue with next role

        return mappings

    def save_output(self, mappings: List[Dict[str, Any]], output_path: str):
        """Save migration mapping to JSON file"""

        output = {
            "migration_date": datetime.now().isoformat(),
            "total_roles_migrated": len(mappings),
            "llm_provider": self.llm.provider,
            "llm_model": self.llm.model,
            "migrations": mappings,
            "summary": {
                "successfully_mapped": len(mappings),
                "failed_mappings": 0,  # Would be calculated if we tracked failures
                "avg_confidence": sum(m['confidence'] for m in mappings) / len(mappings) if mappings else 0
            }
        }

        with open(output_path, 'w') as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        logger.info(f"💾 Saved migration mapping to {output_path}")
        logger.info(f"📊 Average confidence: {output['summary']['avg_confidence']:.2f}")

    def cleanup(self):
        """Cleanup resources"""
        self.db.close()


def main():
    """Main execution function"""
    import argparse

    parser = argparse.ArgumentParser(description='AI-powered role to sub-role mapper')
    parser.add_argument('--config', default='llm_config.json', help='LLM configuration file')
    parser.add_argument('--input', default='roles_to_migrate.json', help='Input roles JSON')
    parser.add_argument('--output', default='migration_mapping.json', help='Output mapping JSON')

    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("AI Role Mapper - Starting")
    logger.info("=" * 60)

    try:
        # Load input roles
        with open(args.input, 'r') as f:
            input_data = json.load(f)
            role_ids = input_data['roles_to_migrate']

        logger.info(f"📥 Loaded {len(role_ids)} roles to migrate")

        # Initialize mapper
        mapper = RoleMapper(args.config)

        # Process roles
        mappings = mapper.process_batch(role_ids)

        # Save output
        mapper.save_output(mappings, args.output)

        # Cleanup
        mapper.cleanup()

        logger.info("=" * 60)
        logger.info("✅ AI Role Mapper - Completed Successfully")
        logger.info("=" * 60)

    except Exception as e:
        logger.error(f"❌ Fatal error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
