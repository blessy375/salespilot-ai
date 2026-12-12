import json
from uuid import uuid4

from database import supabase
from logging_service import (
    run_logged_agent,
    calculate_cost
)

print("=" * 60)
print("SALESPILOT AI - PERFORMANCE LOGGING TEST")
print("=" * 60)

# Verify cost calculation

cost = calculate_cost(
    "gemini-3.5-flash-lite",
    1000,
    200
)

assert cost == 0.0008, "Incorrect cost calculation"

print("[PASS] Cost calculation")

# Create synthetic lead

lead = supabase.table("leads").insert({
    "name": "Performance Test Customer",
    "email": f"performance-{uuid4().hex[:8]}@example.com",
    "company": "Demo Technology Company",
    "source": "test",
    "status": "new",
    "email_consent": False
}).execute().data[0]

lead_id = lead["id"]

print("[PASS] Synthetic lead created")

# Execute autonomous agent

message = (
    "We need to hire 10 Python developers. "
    "Our budget is INR 500000. "
    "We need them within 30 days. "
    "I am the hiring decision maker."
)

response = run_logged_agent(
    lead_id,
    message
)

print("\nAI RESPONSE:")
print(json.dumps(response, indent=2, default=str))

assert response.get("success"), "Agent execution failed"

print("[PASS] Agent execution")

assert response.get("logging_success"), "Logging failed"

print("[PASS] Performance logging")

# Retrieve stored logs

logs = supabase.table("agent_logs") \
    .select("*") \
    .eq("lead_id", lead_id) \
    .execute().data or []

response_logs = [
    log for log in logs
    if log["action"] == "agent_response"
]

tool_logs = [
    log for log in logs
    if log["action"] == "tool_execution"
]

assert len(response_logs) == 1

print("[PASS] Agent response stored in Supabase")

record = response_logs[0]

assert record["input_tokens"] > 0

print("[PASS] Input token tracking")

assert record["output_tokens"] > 0

print("[PASS] Output token tracking")

assert record["latency_ms"] > 0

print("[PASS] Latency tracking")

assert record["cost_usd"] is not None

print("[PASS] Estimated cost tracking")

assert len(tool_logs) > 0
assert len(tool_logs) == len(
    response.get("tools_executed", [])
)

print("[PASS] Tool execution tracking")

summary = {
    "total_tests": 10,
    "passed": 10,
    "failed": 0,
    "model": record["model"],
    "input_tokens": record["input_tokens"],
    "output_tokens": record["output_tokens"],
    "latency_ms": record["latency_ms"],
    "estimated_cost_usd": record["cost_usd"],
    "tool_executions": len(tool_logs),
    "cost_basis": "Standard paid-tier estimate"
}

with open(
    "logging_test_results.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=2, default=str)

print("\n" + "=" * 60)
print("PERFORMANCE SUMMARY")
print("=" * 60)

print(json.dumps(summary, indent=2))

print("\nALL 10 LOGGING TESTS PASSED")
print("Results saved to logging_test_results.json")