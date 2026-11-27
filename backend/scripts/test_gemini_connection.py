import os
import dotenv
from google import genai

# Load backend/.env
dotenv.load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    print("ERROR: GEMINI_API_KEY is not set in backend/.env")
    exit(1)

print(f"GEMINI_API_KEY is loaded (length: {len(api_key)}). Testing client connection...")

try:
    client = genai.Client(api_key=api_key)
    print("Client initialized successfully.")
    
    # Try candidate models
    candidate_models = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
        "gemini-1.5-pro"
    ]
    
    working_model = None
    for model_name in candidate_models:
        print(f"\nTesting model: {model_name}...")
        try:
            response = client.models.generate_content(
                model=model_name,
                contents="Say 'Hello from EduPredict AI' in 5 words or less."
            )
            print(f"SUCCESS with {model_name}! Response: {response.text.strip()}")
            working_model = model_name
            break
        except Exception as e:
            print(f"Failed with {model_name}: {type(e).__name__} - {str(e)[:150]}")
            
    if working_model:
        print(f"\nPRIMARY WORKING MODEL FOUND: {working_model}")
    else:
        # Try listing models
        print("\nAttempting to list available models via client.models.list()...")
        try:
            for m in client.models.list():
                if "gemini" in m.name:
                    print(f"Available model: {m.name}")
        except Exception as list_err:
            print(f"Could not list models: {list_err}")

except Exception as e:
    print(f"Initialization or Client Error: {type(e).__name__} - {e}")

