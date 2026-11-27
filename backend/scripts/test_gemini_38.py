import os
import dotenv
from google import genai

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

models_to_test = [
    "models/gemini-3.8-flash",
    "models/gemini-3.5-flash",
    "models/gemini-3.1-flash-lite",
    "models/gemini-3.1-pro-preview",
    "models/gemini-flash-latest",
    "gemini-3.8-flash",
    "gemini-3.5-flash"
]

for m in models_to_test:
    print(f"\nTesting: {m}...", flush=True)
    try:
        res = client.models.generate_content(
            model=m,
            contents="Generate 1 multiple choice question about Binary Search Trees in JSON format."
        )
        print(f"--> SUCCESS with {m}! Response length: {len(res.text)}", flush=True)
        print(f"Sample response:\n{res.text[:250]}\n...", flush=True)
        break
    except Exception as err:
        print(f"--> FAILED with {m}: {type(err).__name__} - {err}", flush=True)

