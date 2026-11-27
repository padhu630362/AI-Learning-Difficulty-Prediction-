import os
import json
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20000))

# Try models with 1-shot retry on 503
candidate_models = [
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3.5-flash",
    "gemini-3.6-flash",
    "gemini-flash-latest"
]

prompt = """You are a computer science professor. Generate a 3-question multiple choice practice quiz for college students.
Topic: Binary Search Trees & Inorder Traversal
Subject: Data Structures
Difficulty: Medium

Return ONLY a valid JSON array of 3 objects with this exact schema:
[
  {
    "id": 1,
    "question": "Question text here?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_option": "A",
    "explanation": "Why A is correct and why other options are incorrect."
  }
]
"""

for model_name in candidate_models:
    print(f"\n--- Attempting model: {model_name} ---", flush=True)
    for attempt in range(2):
        t0 = time.time()
        try:
            res = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )
            elapsed = round(time.time() - t0, 2)
            print(f">>> SUCCESS with {model_name} in {elapsed}s!", flush=True)
            text = res.text.strip()
            parsed = json.loads(text)
            print(f"Generated {len(parsed)} questions. First question:\n{json.dumps(parsed[0], indent=2)}")
            exit(0)
        except Exception as e:
            elapsed = round(time.time() - t0, 2)
            err_str = str(e)
            print(f"Attempt {attempt+1} failed in {elapsed}s: {type(e).__name__} - {err_str[:120]}", flush=True)
            if "503" in err_str:
                time.sleep(2)
            else:
                break

