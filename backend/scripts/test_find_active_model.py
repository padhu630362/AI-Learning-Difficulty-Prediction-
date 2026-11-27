import os
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=10000))

# Models to test in order of preference
models = [
    "gemini-flash-latest",
    "gemini-flash-lite-latest",
    "gemini-pro-latest",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
    "gemma-4-31b-it"
]

for m in models:
    t0 = time.time()
    print(f"Testing {m}...", flush=True)
    try:
        res = client.models.generate_content(
            model=m,
            contents="Say 'ONLINE' in 1 word."
        )
        dur = round(time.time() - t0, 2)
        print(f">>> SUCCESS with {m} in {dur}s! Output: {res.text.strip()}\n", flush=True)
        break
    except Exception as e:
        dur = round(time.time() - t0, 2)
        err_msg = str(e)
        if "404" in err_msg:
            status = "404 Not Found / Unsupported"
        elif "429" in err_msg:
            status = "429 Quota Exceeded"
        elif "Timeout" in type(e).__name__ or "timeout" in err_msg.lower():
            status = "Timeout"
        else:
            status = f"{type(e).__name__}: {err_msg[:120]}"
        print(f"--- FAILED with {m} in {dur}s ({status})", flush=True)

