import os
import sys
import dotenv
from google import genai

dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))
api_key = os.getenv('GEMINI_API_KEY')
print("Initializing client...", flush=True)
client = genai.Client(api_key=api_key)

# Let's inspect the models available that support generateContent
print("Listing models with supported actions...", flush=True)
generate_models = []
try:
    for m in client.models.list():
        methods = getattr(m, 'supported_generation_methods', None) or getattr(m, 'supported_actions', [])
        # print first 5
        print(f"Model: {m.name} | Methods/Actions: {methods}", flush=True)
        if 'generateContent' in str(methods) or not methods:
            generate_models.append(m.name)
except Exception as e:
    print(f"Error listing: {e}", flush=True)

print(f"\nTotal candidate models: {len(generate_models)}", flush=True)

# Test top 3 candidates
for model_name in generate_models[:5]:
    print(f"\n--- Trying {model_name} ---", flush=True)
    try:
        response = client.models.generate_content(
            model=model_name,
            contents="Say 'OK' in 1 word."
        )
        print(f"SUCCESS! Result from {model_name}: {response.text}", flush=True)
        break
    except Exception as err:
        print(f"Error for {model_name}: {type(err).__name__} - {err}", flush=True)

