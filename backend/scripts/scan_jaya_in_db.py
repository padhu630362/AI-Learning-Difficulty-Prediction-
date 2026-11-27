from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017/')
db = client['edupredict_db']

print("=== SCANNING ALL COLLECTIONS IN edupredict_db FOR 'jaya' ===")
found_any = False
for coll_name in sorted(db.list_collection_names()):
    coll = db[coll_name]
    matches = []
    for doc in coll.find():
        doc_str = str(doc).lower()
        if 'jaya' in doc_str:
            matches.append(doc)
    if matches:
        found_any = True
        print(f"\nCollection '{coll_name}': {len(matches)} matches")
        for m in matches[:3]:
            # print without huge blobs
            print("  - ID:", m.get('id'), "| _id:", m.get('_id'), "| name:", m.get('name') or m.get('full_name') or m.get('title'))
            if 'email' in m:
                print("    Email:", m.get('email'))
            if 'username' in m:
                print("    Username:", m.get('username'))
            if 'notes' in m:
                print("    Notes:", m.get('notes'))

if not found_any:
    print("No references to 'jaya' found anywhere in edupredict_db!")

