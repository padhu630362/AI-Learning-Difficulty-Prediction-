import os

search_terms = [
    "Command Center",
    "Cohort",
    "Telemetry",
    "AI Practice",
    "AI Evaluation",
    "AI Prediction",
    "AI Learning Difficulty",
    "AI_PARSE_ERROR"
]

found = []
for root, dirs, files in os.walk("frontend/src"):
    for f in files:
        if f.endswith((".jsx", ".js")):
            p = os.path.join(root, f)
            with open(p, "r", encoding="utf-8") as file:
                for idx, line in enumerate(file):
                    for term in search_terms:
                        if term.lower() in line.lower():
                            found.append((f, idx + 1, term, line.strip()))

print(f"Total occurrences found: {len(found)}")
for item in found[:40]:
    print(f"{item[0]}:{item[1]} [{item[2]}] -> {item[3]}")
if len(found) > 40:
    print(f"... and {len(found) - 40} more.")

