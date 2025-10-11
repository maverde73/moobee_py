"""
Test database connection and role extraction
"""
import sys
import os
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from db.skills_roles.reader import get_role_by_subrole_id
from db.skills_roles.matching import match_role
from db.utils import get_engine

def test_database_connection():
    """Test basic database connection"""
    print("=" * 60)
    print("DATABASE CONNECTION TEST")
    print("=" * 60)

    try:
        engine = get_engine()
        print("✅ Database engine created successfully")

        # Test connection with a simple query
        with engine.connect() as conn:
            result = conn.execute("SELECT 1")
            print("✅ Database connection test passed")

        return True
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return False

def test_role_matching():
    """Test role matching functions"""
    print("\n" + "=" * 60)
    print("ROLE MATCHING TEST")
    print("=" * 60)

    test_roles = [
        "Junior Front-end Developer",
        "Frontend Developer",
        "Front End Developer",
        "React Developer"
    ]

    for role in test_roles:
        print(f"\n🔍 Testing role: '{role}'")

        try:
            # Test sub-role match
            match_s = match_role(role, subrole=True)
            if match_s:
                print(f"   ✅ Sub-role match found:")
                print(f"      ID: {match_s['matched_id']}")
                print(f"      Name: {match_s['matched_role']}")

                # Get parent role
                try:
                    father = get_role_by_subrole_id(match_s['matched_id'])
                    if father:
                        print(f"      Parent Role ID: {father['id_role']}")
                        print(f"      Parent Role: {father['Role']}")
                except Exception as e:
                    print(f"      ⚠️  Could not get parent role: {e}")
            else:
                print(f"   ℹ️  No sub-role match, trying role match...")
                match_r = match_role(role, subrole=False)
                if match_r:
                    print(f"   ✅ Role match found:")
                    print(f"      ID: {match_r['matched_id']}")
                    print(f"      Name: {match_r['matched_role']}")
                else:
                    print(f"   ❌ No match found")

        except Exception as e:
            print(f"   ❌ Error during matching: {e}")
            import traceback
            traceback.print_exc()

def test_specific_subrole():
    """Test specific sub-role lookup"""
    print("\n" + "=" * 60)
    print("SPECIFIC SUB-ROLE TEST")
    print("=" * 60)

    test_sub_role_ids = [1, 2, 3, 5, 10]  # Test some known IDs

    for sub_role_id in test_sub_role_ids:
        print(f"\n🔍 Testing sub_role_id: {sub_role_id}")

        try:
            result = get_role_by_subrole_id(sub_role_id)
            if result:
                print(f"   ✅ Found:")
                print(f"      Role ID: {result['id_role']}")
                print(f"      Role Name: {result['Role']}")
            else:
                print(f"   ℹ️  No role found for sub_role_id {sub_role_id}")
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    print("\n🚀 Starting Database Tests\n")

    # Test 1: Basic connection
    if not test_database_connection():
        print("\n❌ Database connection failed. Stopping tests.")
        sys.exit(1)

    # Test 2: Role matching
    test_role_matching()

    # Test 3: Specific sub-role lookups
    test_specific_subrole()

    print("\n" + "=" * 60)
    print("✅ ALL TESTS COMPLETED")
    print("=" * 60)
