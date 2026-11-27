import os

def search_text(root_dirs, target):
    matches = []
    for r_dir in root_dirs:
        for root, dirs, files in os.walk(r_dir):
            if any(x in root for x in ['venv', 'node_modules', '.git', '__pycache__', 'dist', 'build']):
                continue
            for f in files:
                if f.endswith(('.py', '.js', '.jsx', '.json')):
                    fp = os.path.join(root, f)
                    try:
                        with open(fp, 'r', encoding='utf-8', errors='ignore') as fh:
                            content = fh.read()
                            if target.lower() in content.lower():
                                matches.append(fp)
                    except Exception:
                        pass
    return matches

print("1. 'Data Structures & Algorithms':", search_text(['backend', 'frontend/src'], 'Data Structures & Algorithms'))
print("2. 'seed':", search_text(['backend', 'frontend/src'], 'seed'))
print("3. 'init_db':", search_text(['backend', 'frontend/src'], 'init_db'))
print("4. 'Linear Algebra':", search_text(['backend', 'frontend/src'], 'Linear Algebra'))

