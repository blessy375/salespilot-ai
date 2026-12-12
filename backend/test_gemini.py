import os
from pathlib import Path
from dotenv import load_dotenv
from google import genai

load_dotenv(Path(__file__).resolve().parent / ".env")

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    raise RuntimeError("GEMINI_API_KEY is missing.")

client = genai.Client(api_key=api_key)

print("Checking Gemini API connection...\n")

try:
    models = list(client.models.list())

    print("[OK] Gemini API connected successfully!")
    print("\nAvailable Gemini Flash models:\n")

    for model in models:
        if model.name and "flash" in model.name.lower():
            print(model.name)

except Exception as e:
    print(f"[ERROR] {type(e).__name__}")
    print("Check API key, permissions and network connection.")