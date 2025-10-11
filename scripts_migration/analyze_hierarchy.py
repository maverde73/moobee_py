import json

# Load JSON
with open('migration_mapping_categorized.json', 'r') as f:
    data = json.load(f)

migrations = data['migrations']

# Build parent-child map
parent_map = {}
child_set = set()

for m in migrations:
    parent = m['parent_role_name']
    child = m['old_role_name']
    parent_id = m['parent_role_id']
    
    if parent not in parent_map:
        parent_map[parent] = {'id': parent_id, 'children': []}
    parent_map[parent]['children'].append(child)
    child_set.add(child)

# Find roles that are BOTH parent and child (circular references)
circular = []
for parent in parent_map.keys():
    if parent in child_set:
        circular.append({
            'role': parent,
            'as_parent_of': parent_map[parent]['children'],
            'as_child_of': [p for p, data in parent_map.items() if parent in data['children']]
        })

print("🔴 CIRCULAR REFERENCES (roles that are both parent AND child):")
print(json.dumps(circular, indent=2))

# Find parents with only 1 child
single_child_parents = {p: data for p, data in parent_map.items() if len(data['children']) == 1}

print("\n⚠️ PARENTS WITH ONLY 1 CHILD (should these be sub-roles instead?):")
for parent, data in sorted(single_child_parents.items()):
    print(f"  - {parent} → {data['children'][0]}")

# Find parents with multiple children
multi_child_parents = {p: data for p, data in parent_map.items() if len(data['children']) > 1}

print(f"\n✅ PARENTS WITH MULTIPLE CHILDREN ({len(multi_child_parents)}):")
for parent, data in sorted(multi_child_parents.items(), key=lambda x: -len(x[1]['children'])):
    print(f"  - {parent} ({len(data['children'])} children): {', '.join(data['children'][:3])}...")

# Recommendation
print("\n📋 RECOMMENDATION:")
print(f"1. Remove {len(circular)} circular references")
print(f"2. Convert {len(single_child_parents)} single-child parents to sub-roles")
print(f"3. Keep {len(multi_child_parents)} multi-child parents as categories")
