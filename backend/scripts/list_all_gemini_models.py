import os
import dotenv
from google import genai

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
client = genai.Client(api_key=api_key)

models = list(client.models.list())
print(f"Total models returned by API: {len(models)}")
for m in models:
    methods = getattr(m, 'supported_generation_methods', None) or getattr(m, 'supported_actions', [])
    print(f"- {m.name} | Methods: {methods}")

