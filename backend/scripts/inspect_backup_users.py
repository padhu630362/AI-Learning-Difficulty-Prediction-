import json

with open('backend/data/backups/pre_three_account_cleanup_20261030_041825/users.json', 'r') as f:
    users = json.load(f)
    print('Total users in backup:', len(users))
    for u in users:
        if u.get('id') in [8, 26, 35]:
            print(f"ID {u.get('id')}: {u.get('username')} | {u.get('email')} | role={u.get('role')} | full_name={u.get('full_name')}")

