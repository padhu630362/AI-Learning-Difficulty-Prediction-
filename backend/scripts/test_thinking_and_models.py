import os
import time
import dotenv
from google import genai
from google.genai import types

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

print("--- Testing gemma-4-26b-a4b-it ---", flush=True)
try:
    t0 = time.time()
    res = client.models.generate_content(
        model="models/gemma-4-26b-a4b-it",
        contents="Generate 1 JSON multiple choice question about Stack vs Queue: {\"question\": \"...\", \"options\": [\"A\", \"B\", \"C\", \"D\"], \"correct_option\": \"A\", \"explanation\": \"...\"}"
    )
    print(f"Gemma 26b SUCCESS in {round(time.time()-t0, 2)}s! Output:\n{res.text[:300]}", flush=True)
except Exception as e:
    print(f"Gemma 26b failed: {e}", flush=True)

print("\n--- Testing gemini-3.8-flash with thinking_budget=0 ---", flush=True)
try:
    t0 = time.time()
    config = types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_budget=0)
    )
    res = client.models.generate_content(
        model="models/gemini-3.8-flash",
        contents="Say 'OK'",
        config=config
    )
    print(f"Gemini 3.8 flash SUCCESS in {round(time.time()-t0, 2)}s! Output: {res.text}", flush=True)
except Exception as e:
    print(f"Gemini 3.8 flash failed: {e}", flush=True)

print("\n--- Testing gemini-3.5-flash-lite with thinking_budget=0 ---", flush=True)
try:
    t0 = time.time()
    config = types.GenerateContentConfig(
        thinking_config=types.ThinkingConfig(thinking_budget=0)
    )
    res = client.models.generate_content(
        model="models/gemini-3.5-flash-lite",
        contents="Say 'OK'",
        config=config
    )
    print(f"Gemini 3.5 flash lite SUCCESS in {round(time.time()-t0, 2)}s! Output: {res.text}", flush=True)
except Exception as e:
    print(f"Gemini 3.5 flash lite failed: {e}", flush=True)

