import os
import dotenv
from collections import defaultdict

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
from backend.database.mongo import MongoManager

def audit():
    mongo = MongoManager.get_instance()
    if not mongo.is_connected:
        mongo.connect()
    db = mongo.db

    print("=================== CONVERSATIONS AUDIT ===================")
    convs = list(db.conversations.find({}))
    print(f"Total conversation records: {len(convs)}")

    pair_groups = defaultdict(list)
    for c in convs:
        p1 = c.get('participant1_id')
        p2 = c.get('participant2_id')
        key = tuple(sorted([p1, p2]))
        pair_groups[key].append(c)

    for pair, group in pair_groups.items():
        print(f"\nParticipant Pair {pair}: {len(group)} conversation record(s)")
        for c in group:
            cid = c.get('id')
            msgs = list(db.chat_messages.find({'conversation_id': cid}))
            print(f"  - Conv ID {cid}: created_at={c.get('created_at')}, updated_at={c.get('updated_at')}, messages={len(msgs)}")
            for m in msgs:
                print(f"      * Msg ID {m.get('id')}: sender={m.get('sender_id')}, sent_at={m.get('sent_at')}, text='{m.get('message_text')}'")

    print("\n=================== NOTIFICATIONS AUDIT ===================")
    notifs = list(db.notifications.find({}))
    print(f"Total notification records: {len(notifs)}")

    user_groups = defaultdict(list)
    for n in notifs:
        uid = n.get('user_id')
        user_groups[uid].append(n)

    for uid, group in user_groups.items():
        print(f"\nUser {uid}: {len(group)} notification(s)")
        event_groups = defaultdict(list)
        for n in group:
            event_key = (n.get('title'), n.get('message'), n.get('category'))
            event_groups[event_key].append(n)

        for event_key, items in event_groups.items():
            print(f"  Event '{event_key[0]}' (Category: {event_key[2]}): {len(items)} record(s)")
            for item in items:
                print(f"    - Notif ID {item.get('id')}: is_read={item.get('is_read')}, created_at={item.get('created_at')}")

if __name__ == '__main__':
    audit()

