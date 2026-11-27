import os
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=15000))

models = [
    "models/gemini-3.5-flash",
    "models/gemini-3.1-flash-lite",
    "models/gemini-3-flash-preview",
    "models/gemini-3.1-flash-lite-preview",
    "models/gemma-4-31b-it",
    "models/gemini-flash-latest",
    "models/gemini-flash-lite-latest"
]

for m in models:
    t0 = time.time()
    print(f"Testing {m}...", end=" ", flush=True)
    try:
        res = client.models.generate_content(
            model=m,
            contents="Say 'OK' in 1 word."
        )
        print(f"SUCCESS in {round(time.time()-t0, 2)}s! Output: {res.text.strip()}", flush=True)
    except Exception as e:
        print(f"FAILED in {round(time.time()-t0, 2)}s: {str(e)[:80]}", flush=True)

