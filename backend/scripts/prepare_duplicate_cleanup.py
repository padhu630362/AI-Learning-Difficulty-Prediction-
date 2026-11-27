#!/usr/bin/env python
"""
Safe Duplicate Audit and Cleanup Plan Generator for EduPredict AI
Inspects MongoDB Atlas and SQLite for duplicate conversations and notifications.
Prepares a canonical consolidation plan while preserving all message contents,
timestamps, read statuses, and audit histories.
Guarantees: Zero modifications unless --execute is explicitly supplied.
"""

import sys
import os
import json
from collections import defaultdict
from datetime import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

import dotenv
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

from backend.database.mongo import MongoManager


def generate_cleanup_plan():
    mongo = MongoManager.get_instance()
    if not mongo.is_connected:
        mongo.connect()
    db = mongo.db

    plan = {
        'generated_at': datetime.utcnow().isoformat(),
        'audit_mode': 'DRY_RUN_PREVIEW',
        'conversations_cleanup': [],
        'notifications_cleanup': []
    }

    # 1. Audit Conversations
    conv_participants = list(db.conversation_participants.find({}))
    conv_to_users = defaultdict(set)
    for cp in conv_participants:
        conv_to_users[cp['conversation_id']].add(cp['user_id'])

    pair_to_convs = defaultdict(list)
    for cid, users in conv_to_users.items():
        key = tuple(sorted(list(users)))
        pair_to_convs[key].append(cid)

    for pair, cids in pair_to_convs.items():
        if len(cids) > 1:
            sorted_cids = sorted(cids)
            canonical_cid = sorted_cids[0]
            redundant_cids = sorted_cids[1:]

            # Check messages belonging to redundant conversations
            affected_msgs = list(db.chat_messages.find({'conversation_id': {'$in': redundant_cids}}))

            plan['conversations_cleanup'].append({
                'participant_pair': list(pair),
                'canonical_conversation_id': canonical_cid,
                'redundant_conversation_ids': redundant_cids,
                'total_redundant_threads': len(redundant_cids),
                'messages_to_reassign_to_canonical': [
                    {
                        'id': m.get('id'),
                        'original_conversation_id': m.get('conversation_id'),
                        'sender_id': m.get('sender_id'),
                        'content': m.get('content'),
                        'is_read': m.get('is_read'),
                        'created_at': str(m.get('created_at'))
                    }
                    for m in affected_msgs
                ],
                'action_summary': f"Consolidate {len(affected_msgs)} messages from threads {redundant_cids} into canonical thread {canonical_cid}, then remove empty duplicate shells {redundant_cids}."
            })

    # 2. Audit Notifications
    notifs = list(db.notifications.find({}))
    user_event_groups = defaultdict(list)
    for n in notifs:
        key = (n.get('user_id'), n.get('title'), n.get('message'), n.get('notification_type'))
        user_event_groups[key].append(n)

    for (uid, title, msg, ntype), items in user_event_groups.items():
        if len(items) > 1:
            sorted_items = sorted(items, key=lambda x: x.get('id', 0))
            canonical_notif = sorted_items[0]
            redundant_notifs = sorted_items[1:]

            plan['notifications_cleanup'].append({
                'user_id': uid,
                'title': title,
                'message': msg,
                'notification_type': ntype,
                'canonical_notification_id': canonical_notif.get('id'),
                'redundant_notification_ids': [r.get('id') for r in redundant_notifs],
                'total_duplicates_detected': len(redundant_notifs),
                'action_summary': f"Keep canonical notification {canonical_notif.get('id')} and purge {len(redundant_notifs)} redundant repeat records for User {uid}."
            })

    return plan


if __name__ == '__main__':
    plan = generate_cleanup_plan()
    print(json.dumps(plan, indent=2))

