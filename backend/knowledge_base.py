
import json
from database import supabase


def get_services(demo_mode=False):
    query = (
        supabase.table("services")
        .select("*")
        .eq("active", True)
    )

    if not demo_mode:
        query = query.eq("verified", True)

    result = query.execute()
    return result.data or []


def get_knowledge_context(demo_mode=False):
    services = get_services(demo_mode)

    if not services:
        return (
            "No approved service information is available. "
            "Refer the customer to a human representative."
        )

    knowledge = []

    for service in services:
        knowledge.append({
            "service_name": service["name"],
            "category": service["category"],
            "description": service["description"],
            "features": service["features"],
            "pricing_type": service["pricing_type"],
            "price": service["price"],
            "currency": service["currency"],
            "max_discount_percent": service["max_discount_percent"],
            "terms": service["terms"],
            "verified": service["verified"]
        })

    context = {
        "mode": "DEMONSTRATION" if demo_mode else "PRODUCTION",
        "instructions": [
            "Use only the supplied service information.",
            "Unverified services are demonstration data only.",
            "Never present demonstration services as confirmed offerings.",
            "Never invent prices, discounts or guarantees.",
            "Refer custom pricing requests to a human representative.",
            "Never claim an action succeeded without tool confirmation."
        ],
        "services": knowledge
    }

    return json.dumps(context, indent=2, default=str)


if __name__ == "__main__":
    services = get_services(demo_mode=True)

    print("=" * 60)
    print("SALESPILOT AI - KNOWLEDGE BASE")
    print("=" * 60)

    print(f"\nTotal services retrieved: {len(services)}")

    for service in services:
        print(f"[OK] {service['name']}")

    print("\nKNOWLEDGE CONTEXT:")
    print(get_knowledge_context(demo_mode=True))

    print("\nProduction verified services:")
    print(len(get_services(demo_mode=False)))
