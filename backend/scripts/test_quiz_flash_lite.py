import os
import json
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=15000))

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

print("Sending quiz generation to models/gemini-3.1-flash-lite...", flush=True)
t0 = time.time()
res = client.models.generate_content(
    model="models/gemini-3.1-flash-lite",
    contents=prompt,
    config=types.GenerateContentConfig(
        response_mime_type="application/json",
        temperature=0.4
    )
)
elapsed = round(time.time() - t0, 2)
print(f"SUCCESS in {elapsed}s! Output:\n{res.text}")

parsed = json.loads(res.text)
print(f"\nParsed {len(parsed)} questions successfully!")
for q in parsed:
    print(f"Q{q['id']}: {q['question']}")
    print(f"  Options ({len(q['options'])}): {q['options']}")
    print(f"  Correct: {q['correct_option']}")
    print(f"  Explanation: {q['explanation'][:70]}...")

