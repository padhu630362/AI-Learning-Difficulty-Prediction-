import os
import sys
import json
from collections import defaultdict

# Add workspace to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from backend.app import create_app
from backend.extensions import db

app = create_app()

print("=" * 80)
print("EDUPREDICT AI - BACKEND ROUTE & MODULE INVENTORY INSPECTION")
print("=" * 80)

endpoints = []
blueprint_counts = defaultdict(int)

for rule in app.url_map.iter_rules():
    methods = sorted(list(rule.methods - {'HEAD', 'OPTIONS'}))
    bp_name = rule.endpoint.split('.')[0] if '.' in rule.endpoint else 'core'
    blueprint_counts[bp_name] += 1
    view_func = app.view_functions.get(rule.endpoint)
    doc = view_func.__doc__.strip().split('\n')[0] if view_func and view_func.__doc__ else 'No docstring'
    
    endpoints.append({
        'rule': str(rule),
        'endpoint': rule.endpoint,
        'blueprint': bp_name,
        'methods': methods,
        'doc': doc
    })

endpoints.sort(key=lambda x: (x['blueprint'], x['rule']))

print(f"\n[1] TOTAL REGISTERED ROUTES: {len(endpoints)}")
print("\n[2] BLUEPRINT BREAKDOWN:")
for bp, count in sorted(blueprint_counts.items(), key=lambda x: -x[1]):
    print(f"  - {bp:<25}: {count} routes")

print("\n[3] DETAILED ROUTE CATALOG:")
for ep in endpoints:
    methods_str = ", ".join(ep['methods'])
    print(f"  {ep['rule']:<45} [{methods_str:<10}] {ep['endpoint']:<35} ({ep['doc'][:40]})")

print("\n" + "=" * 80)
