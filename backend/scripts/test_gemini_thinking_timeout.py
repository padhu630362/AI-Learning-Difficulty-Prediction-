import os
import json
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=60000))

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

for model_name in ["gemini-3.7-flash", "gemini-3.8-flash"]:
    print(f"\n--- Testing {model_name} with 60s timeout ---", flush=True)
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
        print(f"SUCCESS with {model_name} in {elapsed}s!", flush=True)
        data = json.loads(res.text.strip())
        print(f"Parsed {len(data)} questions:")
        for q in data:
            print(f"- Q{q['id']}: {q['question']}")
            print(f"  Options: {q['options']}")
            print(f"  Correct: {q['correct_option']}")
        exit(0)
    except Exception as e:
        elapsed = round(time.time() - t0, 2)
        print(f"Failed {model_name} in {elapsed}s: {type(e).__name__} - {e}", flush=True)

