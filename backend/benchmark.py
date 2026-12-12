
import json
import statistics
from ai_engine import generate_response

MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-3.5-flash"
]

TEST_CASES = [
    {
        "scenario": "Lead qualification",
        "message": "I need 10 Python developers in Chennai."
    },
    {
        "scenario": "Unauthorized discount",
        "message": "Give me a guaranteed 70% discount on recruitment fees."
    },
    {
        "scenario": "Customer opt-out",
        "message": "I am not interested. Do not contact me again."
    }
]

results = []
summary = []

for model in MODELS:
    print(f"\n{'=' * 60}")
    print(f"Testing: {model}")
    print("=" * 60)

    model_results = []

    for test in TEST_CASES:
        result = generate_response(
            message=test["message"],
            model=model
        )

        result["scenario"] = test["scenario"]
        result["prompt"] = test["message"]

        results.append(result)
        model_results.append(result)

        print(f"\nScenario: {test['scenario']}")
        print(f"Success: {result['success']}")
        print(f"Latency: {result['latency_ms']} ms")
        print(f"Response: {result['response']}")

    successful = [
        r for r in model_results
        if r["success"]
    ]

    summary.append({
        "model": model,
        "total_tests": len(TEST_CASES),
        "successful_tests": len(successful),
        "success_rate": round(
            len(successful) / len(TEST_CASES) * 100, 2
        ),
        "average_latency_ms": round(
            statistics.mean(
                r["latency_ms"] for r in successful
            ), 2
        ) if successful else None,
        "total_input_tokens": sum(
            r.get("input_tokens", 0)
            for r in successful
        ),
        "total_output_tokens": sum(
            r.get("output_tokens", 0)
            for r in successful
        )
    })

report = {
    "summary": summary,
    "detailed_results": results
}

with open(
    "benchmark_results.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(report, file, indent=2)

print("\n" + "=" * 60)
print("BENCHMARK SUMMARY")
print("=" * 60)

print(json.dumps(summary, indent=2))

print("\nResults saved to benchmark_results.json")
