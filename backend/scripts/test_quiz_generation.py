import os
import json
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=25000))

prompt = """You are an expert university computer science and data structures professor.
Generate a 3-question multiple-choice practice quiz for undergraduate students.

Subject: Advanced Data Structures & Algorithms
Topic: Red-Black Trees & Balanced Search Trees
Difficulty: Medium
Question Count: 3

Format your response strictly as a JSON array of objects with these exact keys:
[
  {
    "id": 1,
    "question": "Clear, precise academic question text here",
    "options": [
      "Option A text",
      "Option B text",
      "Option C text",
      "Option D text"
    ],
    "correct_option": "A",
    "explanation": "Clear, thorough explanation of why the correct option is correct and why the alternatives are false."
  }
]

Do not include any Markdown fences like ```json, only the raw JSON string.
"""

print("Sending quiz generation request to gemini-3.5-flash...", flush=True)
t0 = time.time()
try:
    res = client.models.generate_content(
        model="gemini-3.5-flash",
        contents=prompt
    )
    dur = round(time.time() - t0, 2)
    print(f"Response received in {dur}s! Raw text:\n", flush=True)
    text = res.text.strip()
    # Strip any backticks if present
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    print(text)
    
    # Parse and validate JSON
    parsed = json.loads(text)
    print(f"\nSuccessfully parsed {len(parsed)} questions!")
    for q in parsed:
        print(f"Q{q['id']}: {q['question']}")
        print(f"  Options: {q['options']}")
        print(f"  Correct: {q['correct_option']}")
        print(f"  Explanation: {q['explanation'][:80]}...")
except Exception as e:
    print(f"Failed: {e}")

