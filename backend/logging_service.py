import os
from pathlib import Path

from dotenv import load_dotenv
from database import supabase

load_dotenv(Path(__file__).resolve().parent / ".env")


def calculate_cost(model, input_tokens, output_tokens):

    if model == "backend-policy":
        return 0.0

    input_rate = os.getenv("MODEL_INPUT_COST_PER_MILLION")
    output_rate = os.getenv("MODEL_OUTPUT_COST_PER_MILLION")
    priced_model = os.getenv("PRICED_MODEL")

    if (
        input_rate is None
        or output_rate is None
        or model != priced_model
    ):
        return None

    input_cost = (
        input_tokens / 1_000_000
    ) * float(input_rate)

    output_cost = (
        output_tokens / 1_000_000
    ) * float(output_rate)

    return round(input_cost + output_cost, 8)


def log_agent_response(lead_id, response):

    try:
        model = response.get("model", "unknown")

        input_tokens = response.get("input_tokens", 0)
        output_tokens = response.get("output_tokens", 0)

        latency_ms = response.get("latency_ms", 0)

        cost = calculate_cost(
            model,
            input_tokens,
            output_tokens
        )

        tools = response.get("tools_executed", [])

        record = {
            "lead_id": lead_id,
            "model": model,
            "action": "agent_response",
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "latency_ms": latency_ms,
            "cost_usd": cost,
            "success": response.get("success", False),
            "error_message": response.get("error"),
            "metadata": {
                "total_tokens": input_tokens + output_tokens,
                "cost_available": cost is not None,
                "cost_type": "estimated",
                "tools_executed": tools,
                "tool_count": len(tools),
                "successful_tools": sum(
                    1 for tool in tools
                    if tool.get("success")
                ),
                "failed_tools": sum(
                    1 for tool in tools
                    if not tool.get("success")
                ),
                "lead_score": response.get("lead_score"),
                "lead_status": response.get("lead_status")
            }
        }

        result = supabase.table("agent_logs").insert(
            record
        ).execute()

        return {
            "success": bool(result.data),
            "cost_usd": cost,
            "latency_ms": latency_ms
        }

    except Exception as error:

        print(
            "[LOGGING ERROR]",
            type(error).__name__
        )

        return {
            "success": False,
            "error": type(error).__name__
        }


def log_tool_execution(
    lead_id,
    tool_name,
    success,
    error_message=None
):

    try:

        result = supabase.table("agent_logs").insert({
            "lead_id": lead_id,
            "action": "tool_execution",
            "tool_name": tool_name,
            "success": success,
            "error_message": error_message,
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_usd": 0,
            "metadata": {
                "cost_available": True,
                "cost_type": "no_separate_model_charge"
            }
        }).execute()

        return {
            "success": bool(result.data)
        }

    except Exception as error:

        return {
            "success": False,
            "error": type(error).__name__
        }


def run_logged_agent(lead_id, message):

    from autonomous_agent import run_agent

    response = run_agent(lead_id, message)

    logging_result = log_agent_response(
        lead_id,
        response
    )

    for tool in response.get("tools_executed", []):

        log_tool_execution(
            lead_id=lead_id,
            tool_name=tool.get("tool", "unknown"),
            success=tool.get("success", False)
        )

    response["logging_success"] = logging_result.get(
        "success", False
    )

    response["estimated_cost_usd"] = logging_result.get(
        "cost_usd"
    )

    return response


if __name__ == "__main__":

    print("=" * 60)
    print("SALESPILOT AI - PERFORMANCE MONITORING")
    print("=" * 60)

    print("[LOADED] Token consumption tracking")
    print("[LOADED] Response latency tracking")
    print("[LOADED] API cost estimation")
    print("[LOADED] Tool execution logging")
    print("[LOADED] Error tracking")
    print("[LOADED] Supabase logging integration")

    print("\nLogging service loaded successfully.")