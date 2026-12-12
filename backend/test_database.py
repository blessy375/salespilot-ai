from database import supabase

TABLES = [
    "leads",
    "conversations",
    "services",
    "follow_ups",
    "appointments",
    "escalations",
    "agent_logs",
    "daily_reports"
]


def test_database_connection():
    for table in TABLES:
        supabase.table(table).select("id").limit(1).execute()
        print(f"[OK] {table} - Connected")


if __name__ == "__main__":
    test_database_connection()
    print("\nAll 8 database tables connected successfully!")