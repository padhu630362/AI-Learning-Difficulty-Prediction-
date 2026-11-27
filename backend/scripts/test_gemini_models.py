import os
import dotenv
from google import genai

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

test_models = [
    "gemini-2.5-flash-lite",
    "gemini-flash-latest",
    "gemini-3.5-flash",
    "gemini-3.5-flash-lite",
    "gemini-3.7-flash",
    "gemini-3.8-flash",
    "gemini-3-flash-preview",
    "gemini-flash-lite-latest"
]

for m in test_models:
    try:
        res = client.models.generate_content(
            model=m,
            contents="Return exactly the word 'SUCCESS'."
        )
        print(f"MODEL {m}: SUCCESS -> {res.text.strip()}")
    except Exception as e:
        print(f"MODEL {m}: FAILED -> {e}")

