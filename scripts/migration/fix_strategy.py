import json

# Load migrations
with open('migration_mapping_categorized.json', 'r') as f:
    data = json.load(f)

migrations = data['migrations']

# Get list of roles being migrated (should become sub-roles)
roles_to_migrate = set(m['old_role_name'] for m in migrations)

print(f"📊 Total roles to migrate: {len(roles_to_migrate)}\n")

# Strategy 1: Keep only mappings where parent is NOT in the migration list
valid_mappings = []
invalid_mappings = []

for m in migrations:
    parent = m['parent_role_name']
    child = m['old_role_name']
    
    # Check if parent is in the migration list
    if parent in roles_to_migrate:
        invalid_mappings.append(m)
    else:
        valid_mappings.append(m)

print(f"✅ VALID mappings (parent NOT in migration list): {len(valid_mappings)}")
print(f"❌ INVALID mappings (parent IS in migration list): {len(invalid_mappings)}\n")

# Show invalid ones
print("🔴 INVALID MAPPINGS TO FIX:")
for m in invalid_mappings:
    print(f"  - {m['old_role_name']} → {m['parent_role_name']} (CIRCULAR!)")

# Show distribution of valid mappings
parent_count = {}
for m in valid_mappings:
    p = m['parent_role_name']
    parent_count[p] = parent_count.get(p, 0) + 1

print(f"\n✅ VALID PARENT DISTRIBUTION:")
for parent, count in sorted(parent_count.items(), key=lambda x: -x[1]):
    print(f"  - {parent}: {count} sub-roles")

print(f"\n📋 STRATEGY:")
print(f"1. Use {len(valid_mappings)} valid mappings")
print(f"2. Re-map {len(invalid_mappings)} invalid ones to existing parent roles")
print(f"3. All {len(roles_to_migrate)} roles become sub-roles (no new parent roles)")
