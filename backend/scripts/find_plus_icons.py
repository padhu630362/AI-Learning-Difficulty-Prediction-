import os
import re

frontend_dir = os.path.join("frontend", "src")
results = []

for root, dirs, files in os.walk(frontend_dir):
    for f in files:
        if f.endswith((".jsx", ".js")):
            p = os.path.join(root, f)
            with open(p, "r", encoding="utf-8") as file:
                lines = file.readlines()
                for idx, line in enumerate(lines):
                    if "Plus" in line or (">+" in line) or ("> +" in line) or ("+ Add" in line) or ("+ Create" in line) or ("+ New" in line):
                        results.append((f, idx + 1, line.strip()))

print(f"Total matching lines found: {len(results)}")
for r in results:
    print(f"{r[0]}:{r[1]} -> {r[2]}")

