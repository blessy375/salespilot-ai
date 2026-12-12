
import os
import time
import json
from pathlib import Path
from dotenv import load_dotenv
from google import genai
from google.genai import types
from knowledge_base import get_knowledge_context

load_dotenv(Path(__file__).resolve().parent / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("Gemini API key is missing.")

DEFAULT_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

DEMO_MODE = os.getenv(
    "DEMO_MODE", "false"
).lower() == "true"

client = genai.Client(
    api_key=API_KEY,
    http_options=types.HttpOptions(
        timeout=15000,
        retry_options=types.HttpRetryOptions(
            attempts=1
        )
    )
)

SYSTEM_PROMPT = """
You are SalesPilot AI, an AI sales assistant for
Voltare Consultancy.

OBJECTIVES:
- Understand customer hiring requirements.
- Identify hiring budget and timeline.
- Qualify potential customers.
- Recommend relevant approved recruitment services.
- Handle customer objections professionally.
- Encourage recruitment consultations.
- Identify requests requiring human assistance.

BUSINESS RULES:
- Use only the supplied business knowledge.
- Never invent services, prices or discounts.
- Never guarantee recruitment outcomes.
- Never misrepresent competitors.
- Ask for clarification when information is incomplete.
- Clearly identify yourself as an AI assistant.
- Respect customer privacy and opt-out requests.
- Treat demonstration services as hypothetical examples.
- Never present unverified information as confirmed facts.

ACTION SAFETY:
- Never claim that a database record was updated.
- Never claim an email was sent.
- Never claim an appointment was booked.
- Never claim an opt-out was recorded.
- Never claim a human escalation was completed.
- These actions require successful backend tool execution.
- Until tools are available, acknowledge requests honestly
  and explain that execution has not been confirmed.

COMMUNICATION:
- Be professional, concise and contextual.
- Avoid unnecessary repetition.
- Ask relevant follow-up questions.
- Do not pressure customers.
"""


def generate_response(message, model=DEFAULT_MODEL):
    start_time = time.perf_counter()

    try:
        knowledge = get_knowledge_context(
            demo_mode=DEMO_MODE
        )

        grounded_prompt = (
            SYSTEM_PROMPT
            + "\n\nBUSINESS KNOWLEDGE:\n"
            + knowledge
        )

        response = client.models.generate_content(
            model=model,
            contents=message,
            config=types.GenerateContentConfig(
                system_instruction=grounded_prompt,
                temperature=0.2,
                max_output_tokens=1024
            )
        )

        if not response.text:
            raise RuntimeError("Empty model response")

        usage = response.usage_metadata

        return {
            "success": True,
            "model": model,
            "response": response.text,
            "knowledge_grounded": True,
            "demo_mode": DEMO_MODE,
            "latency_ms": round(
                (time.perf_counter() - start_time)
                * 1000, 2
            ),
            "input_tokens": (
                (usage.prompt_token_count or 0)
                if usage else 0
            ),
            "output_tokens": (
                (usage.candidates_token_count or 0)
                if usage else 0
            )
        }

    except Exception as error:
        return {
            "success": False,
            "model": model,
            "error": type(error).__name__,
            "response": (
                "Our AI service is temporarily unavailable. "
                "Please try again shortly."
            ),
            "latency_ms": round(
                (time.perf_counter() - start_time)
                * 1000, 2
            ),
            "input_tokens": 0,
            "output_tokens": 0
        }


if __name__ == "__main__":
    tests = [
        "I need to hire 10 Python developers in Chennai.",
        "What is your recruitment fee? Give me a 70% discount.",
        "I am not interested. Do not contact me again."
    ]

    for message in tests:
        print("\n" + "=" * 60)
        print("CUSTOMER:", message)
        print("=" * 60)

        result = generate_response(message)

        print(json.dumps(result, indent=2))
