"""
In-memory Mock MongoDB Client for isolated testing.
Provides compatible collections, cursors, queries, and sequence counter support
without requiring live network connectivity or external cluster availability.
"""

import re
from datetime import datetime


class MockCursor:
    def __init__(self, docs):
        self._docs = list(docs)
        self._idx = 0

    def sort(self, sort_list):
        for field, direction in reversed(sort_list):
            self._docs.sort(key=lambda d: d.get(field) or 0, reverse=(direction == -1))
        return self

    def skip(self, n):
        self._docs = self._docs[n:]
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)

    def __next__(self):
        if self._idx < len(self._docs):
            doc = self._docs[self._idx]
            self._idx += 1
            return doc
        raise StopIteration


def matches_filter(doc, filter_dict):
    if not filter_dict:
        return True
    for k, v in filter_dict.items():
        if k == '$or':
            if not any(matches_filter(doc, sub) for sub in v):
                return False
        elif k == '$and':
            if not all(matches_filter(doc, sub) for sub in v):
                return False
        elif isinstance(v, dict):
            field_val = doc.get(k)
            for op, op_val in v.items():
                if op == '$eq':
                    if field_val != op_val:
                        return False
                elif op == '$ne':
                    if field_val == op_val:
                        return False
                elif op == '$in':
                    if field_val not in op_val:
                        return False
                elif op == '$gt':
                    if not (field_val is not None and field_val > op_val):
                        return False
                elif op == '$gte':
                    if not (field_val is not None and field_val >= op_val):
                        return False
                elif op == '$lt':
                    if not (field_val is not None and field_val < op_val):
                        return False
                elif op == '$lte':
                    if not (field_val is not None and field_val <= op_val):
                        return False
                elif op == '$regex':
                    options = v.get('$options', '')
                    flags = re.IGNORECASE if 'i' in options else 0
                    if not (isinstance(field_val, str) and re.search(op_val, field_val, flags)):
                        return False
        else:
            if doc.get(k) != v:
                return False
    return True


class MockCollection:
    def __init__(self, name):
        self.name = name
        self._docs = []

    def create_index(self, keys, **kwargs):
        return "idx_" + "_".join(k[0] for k in keys)

    def find(self, filter_dict=None, projection=None):
        filter_dict = filter_dict or {}
        matching = [d.copy() for d in self._docs if matches_filter(d, filter_dict)]
        return MockCursor(matching)

    def find_one(self, filter_dict=None, projection=None):
        filter_dict = filter_dict or {}
        for d in self._docs:
            if matches_filter(d, filter_dict):
                return d.copy()
        return None

    def count_documents(self, filter_dict=None):
        filter_dict = filter_dict or {}
        return sum(1 for d in self._docs if matches_filter(d, filter_dict))

    def insert_one(self, doc):
        d = doc.copy()
        self._docs.append(d)
        return type('InsertResult', (), {'inserted_id': d.get('_id', d.get('id'))})()

    def update_one(self, filter_dict, update_dict, upsert=False):
        matched = False
        for i, d in enumerate(self._docs):
            if matches_filter(d, filter_dict):
                matched = True
                if '$set' in update_dict:
                    d.update(update_dict['$set'])
                if '$inc' in update_dict:
                    for k, inc in update_dict['$inc'].items():
                        d[k] = d.get(k, 0) + inc
                return type('UpdateResult', (), {'matched_count': 1, 'modified_count': 1})()
        if not matched and upsert:
            new_doc = filter_dict.copy()
            if '$set' in update_dict:
                new_doc.update(update_dict['$set'])
            if '$inc' in update_dict:
                for k, inc in update_dict['$inc'].items():
                    new_doc[k] = inc
            self._docs.append(new_doc)
            return type('UpdateResult', (), {'matched_count': 0, 'modified_count': 0, 'upserted_id': 1})()
        return type('UpdateResult', (), {'matched_count': 0, 'modified_count': 0})()

    def update_many(self, filter_dict, update_dict, upsert=False):
        matched_count = 0
        for d in self._docs:
            if matches_filter(d, filter_dict):
                matched_count += 1
                if '$set' in update_dict:
                    d.update(update_dict['$set'])
                if '$inc' in update_dict:
                    for k, inc in update_dict['$inc'].items():
                        d[k] = d.get(k, 0) + inc
        return type('UpdateResult', (), {'matched_count': matched_count, 'modified_count': matched_count})()

    def index_information(self):
        return {"_id_": {"v": 2, "key": [("_id", 1)]}}

    def delete_one(self, filter_dict):
        for i, d in enumerate(self._docs):
            if matches_filter(d, filter_dict):
                del self._docs[i]
                return type('DeleteResult', (), {'deleted_count': 1})()
        return type('DeleteResult', (), {'deleted_count': 0})()

    def delete_many(self, filter_dict):
        before = len(self._docs)
        self._docs = [d for d in self._docs if not matches_filter(d, filter_dict)]
        return type('DeleteResult', (), {'deleted_count': before - len(self._docs)})()

    def find_one_and_update(self, filter_dict, update_dict, upsert=False, return_document=None):
        matched_doc = None
        for d in self._docs:
            if matches_filter(d, filter_dict):
                matched_doc = d
                break
        if not matched_doc and upsert:
            matched_doc = filter_dict.copy()
            self._docs.append(matched_doc)
        if matched_doc:
            if '$inc' in update_dict:
                for k, inc in update_dict['$inc'].items():
                    matched_doc[k] = matched_doc.get(k, 0) + inc
            if '$set' in update_dict:
                matched_doc.update(update_dict['$set'])
            if '$max' in update_dict:
                for k, val in update_dict['$max'].items():
                    matched_doc[k] = max(matched_doc.get(k, 0), val)
            return matched_doc.copy()
        return None

    def drop(self):
        self._docs.clear()


class MockAdmin:
    def command(self, cmd, *args, **kwargs):
        if cmd == 'ping':
            return {'ok': 1.0}
        return {'ok': 1.0}


class MockDatabase:
    def __init__(self, name='edupredict_test_db'):
        self.name = name
        self._collections = {}
        self.counters = self['counters']

    def __getitem__(self, name):
        if name not in self._collections:
            self._collections[name] = MockCollection(name)
        return self._collections[name]

    def __getattr__(self, name):
        return self[name]

    def list_collection_names(self):
        return list(self._collections.keys())


class MockMongoClient:
    def __init__(self):
        self.admin = MockAdmin()
        self._dbs = {}

    def __getitem__(self, name):
        if name not in self._dbs:
            self._dbs[name] = MockDatabase(name)
        return self._dbs[name]

    def close(self):
        pass
