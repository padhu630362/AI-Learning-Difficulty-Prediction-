import json

with open('backend/artifacts/evaluation_report.json', 'r') as f:
    data = json.load(f)

print("Keys in evaluation_report:", list(data.keys()))
comp = data.get('candidate_comparison', {})
for k, v in comp.items():
    print(f"Model {k}:", list(v.keys()))
    print(f"   accuracy: {v.get('accuracy')}, f1_macro: {v.get('f1_macro')}")
    print(f"   cv_mean_f1: {v.get('cv_mean_f1')}, high_difficulty_recall: {v.get('high_difficulty_recall')}")

