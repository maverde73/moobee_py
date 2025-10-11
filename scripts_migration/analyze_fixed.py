import json

# Load FIXED mapping
with open('migration_mapping_fixed.json', 'r') as f:
    data = json.load(f)

migrations = data['migrations']

# Get list of roles being migrated
roles_to_migrate = set(m['old_role_name'] for m in migrations)

print(f"📊 Total roles migrated: {len(migrations)}\n")

# Check for circular references
circular = []
for m in migrations:
    parent = m['parent_role_name']
    if parent in roles_to_migrate:
        circular.append({
            'child': m['old_role_name'],
            'parent': parent,
            'confidence': m['confidence']
        })

if circular:
    print(f"🔴 CIRCULAR REFERENCES FOUND: {len(circular)}")
    for c in circular:
        print(f"  - {c['child']} → {c['parent']} (conf: {c['confidence']:.2f})")
else:
    print("✅ NO CIRCULAR REFERENCES - All parents are existing roles!")

# Parent distribution
parent_count = {}
for m in migrations:
    p = m['parent_role_name']
    parent_count[p] = parent_count.get(p, 0) + 1

print(f"\n📈 PARENT DISTRIBUTION ({len(parent_count)} unique parents):")
for parent, count in sorted(parent_count.items(), key=lambda x: -x[1])[:10]:
    print(f"  - {parent}: {count} sub-roles")

# Confidence stats
confidences = [m['confidence'] for m in migrations]
print(f"\n📊 CONFIDENCE STATISTICS:")
print(f"  - Average: {sum(confidences)/len(confidences):.2f}")
print(f"  - Min: {min(confidences):.2f}")
print(f"  - Max: {max(confidences):.2f}")
print(f"  - Low confidence (<0.70): {len([c for c in confidences if c < 0.70])}")

# List low confidence roles
low_conf = [m for m in migrations if m['confidence'] < 0.70]
if low_conf:
    print(f"\n⚠️ LOW CONFIDENCE ROLES:")
    for m in low_conf:
        print(f"  - {m['old_role_name']} → {m['parent_role_name']} ({m['confidence']:.2f})")
