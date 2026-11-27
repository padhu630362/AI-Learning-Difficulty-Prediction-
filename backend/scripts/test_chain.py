import os
import json
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=20000))

CHAIN = [
    "models/gemini-3-flash-preview",
    "models/gemini-3.1-flash-lite",
    "models/gemini-3.1-flash-lite-preview",
    "models/gemini-3.5-flash",
    "models/gemma-4-31b-it"
]

prompt = """You are an expert university professor. Generate a 3-question multiple-choice practice quiz for undergraduate students.

Subject: Advanced Data Structures & Algorithms
Topic: Red-Black Trees & Balanced Search Trees
Difficulty: Medium
Question Count: 3

Return ONLY a valid JSON array of objects with this exact structure:
[
  {
    "id": 1,
    "question": "Question text here?",
    "options": ["Option A", "Option B", "Option C", "Option D"],
    "correct_option": "A",
    "explanation": "Clear pedagogical explanation of why this answer is correct and why other choices are incorrect."
  }
]
"""

successful_model = None
result_text = None

for m in CHAIN:
    print(f"Trying {m}...", flush=True)
    t0 = time.time()
    try:
        res = client.models.generate_content(
            model=m,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.3
            )
        )
        elapsed = round(time.time() - t0, 2)
        print(f"--> SUCCESS with {m} in {elapsed}s!", flush=True)
        successful_model = m
        result_text = res.text
        break
    except Exception as e:
        elapsed = round(time.time() - t0, 2)
        print(f"--> FAILED with {m} in {elapsed}s: {type(e).__name__} - {str(e)[:90]}", flush=True)

if successful_model and result_text:
    print(f"\nFinal working model: {successful_model}")
    parsed = json.loads(result_text)
    print(f"Generated {len(parsed)} questions:")
    for q in parsed:
        print(f" - Q{q['id']}: {q['question']}")
        print(f"   Options: {q['options']}")
        print(f"   Correct Option: {q['correct_option']}")
        print(f"   Explanation: {q['explanation'][:70]}...")
else:
    print("\nAll models in chain failed.")

