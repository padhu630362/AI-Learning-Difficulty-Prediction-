import os
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

test_models = [
    "models/gemini-2.5-flash-lite",
    "models/gemini-3.5-flash-lite",
    "models/gemini-3.1-flash-lite",
    "models/gemma-4-26b-a4b-it",
    "models/gemma-4-31b-it",
    "models/gemini-flash-lite-latest",
    "models/gemini-flash-latest"
]

for m in test_models:
    t0 = time.time()
    print(f"Testing {m}...", end=" ", flush=True)
    try:
        res = client.models.generate_content(
            model=m,
            contents="Say 'OK' in 1 word."
        )
        elapsed = round(time.time() - t0, 2)
        print(f"SUCCESS in {elapsed}s! Result: {res.text.strip()}", flush=True)
    except Exception as e:
        elapsed = round(time.time() - t0, 2)
        print(f"FAILED in {elapsed}s: {type(e).__name__} - {str(e)[:100]}", flush=True)

