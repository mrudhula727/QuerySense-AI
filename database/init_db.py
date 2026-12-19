"""Apply PostgreSQL schema and optional fictional demo seed data to Neon DB."""

import argparse
from pathlib import Path
from app import create_app
from app.extensions import get_db_connection
from app.security.auth import hash_password

ROOT_DIR = Path(__file__).resolve().parent.parent


def apply_sql_file(conn, sql_path: Path) -> None:
    """Execute a SQL file inside a transaction."""
    sql_text = sql_path.read_text(encoding="utf-8")
    with conn.cursor() as cur:
        cur.execute(sql_text)
    conn.commit()


def seed_demo_users_and_tickets(conn) -> None:
    """Insert fictional demo users, mappings, and sample tickets idempotently."""
    demo_password_hash = hash_password("DemoPass123!")

    with conn.cursor() as cur:
        # Super Admin (no company_id)
        cur.execute(
            """
            INSERT INTO Users (company_id, full_name, email, password_hash, role)
            VALUES (NULL, %s, %s, %s, 'super_admin')
            ON CONFLICT (email) WHERE company_id IS NULL DO NOTHING
            """,
            ("Platform Super Admin", "superadmin@querysense.demo", demo_password_hash),
        )

        # Fictional tenant users
        tenant_users = [
            (1, "Alice Admin (ACME)", "admin@acme.demo", "company_admin"),
            (1, "Maya Manager (ACME)", "manager@acme.demo", "department_manager"),
            (1, "Sam Agent (ACME)", "agent@acme.demo", "support_agent"),
            (1, "Chris Customer (ACME)", "customer@acme.demo", "customer"),
            (2, "Nora Admin (NOVA)", "admin@nova.demo", "company_admin"),
            (2, "Dev Agent (NOVA)", "agent@nova.demo", "support_agent"),
            (2, "Pat Customer (NOVA)", "customer@nova.demo", "customer"),
        ]
        for company_id, full_name, email, role in tenant_users:
            cur.execute(
                """
                INSERT INTO Users (company_id, full_name, email, password_hash, role)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (company_id, email) DO NOTHING
                """,
                (company_id, full_name, email, demo_password_hash, role),
            )

        # Map ACME Billing & Delivery departments
        cur.execute("SELECT id, company_id, name FROM Departments")
        dept_map = {(r["company_id"], r["name"]): r["id"] for r in cur.fetchall()}

        cur.execute("SELECT id, company_id, email FROM Users")
        user_map = {(r["company_id"], r["email"]): r["id"] for r in cur.fetchall()}

        members = [
            (1, dept_map.get((1, "Billing & Payments")), user_map.get((1, "agent@acme.demo")), "agent"),
            (1, dept_map.get((1, "Billing & Payments")), user_map.get((1, "manager@acme.demo")), "manager"),
            (2, dept_map.get((2, "Card Operations")), user_map.get((2, "agent@nova.demo")), "agent"),
        ]
        for company_id, dept_id, user_id, member_role in members:
            if dept_id and user_id:
                cur.execute(
                    """
                    INSERT INTO DepartmentMembers (company_id, department_id, user_id, member_role)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (department_id, user_id) DO NOTHING
                    """,
                    (company_id, dept_id, user_id, member_role),
                )

        cat_mappings = [
            (1, "Billing & Payments", dept_map.get((1, "Billing & Payments"))),
            (1, "Refund & Cancellation", dept_map.get((1, "Billing & Payments"))),
            (1, "Delivery & Shipping", dept_map.get((1, "Order Delivery"))),
            (1, "Technical Issue", dept_map.get((1, "Technical Support"))),
            (2, "Billing & Payments", dept_map.get((2, "Card Operations"))),
            (2, "Security & Fraud", dept_map.get((2, "Account Security"))),
        ]
        for company_id, category, dept_id in cat_mappings:
            if dept_id:
                cur.execute(
                    """
                    INSERT INTO CategoryDepartmentMappings (company_id, category, department_id)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (company_id, category) DO NOTHING
                    """,
                    (company_id, category, dept_id),
                )

        # Fictional historical tickets for similarity demo & isolation demo
        acme_cust = user_map.get((1, "customer@acme.demo"))
        acme_agent = user_map.get((1, "agent@acme.demo"))
        acme_billing = dept_map.get((1, "Billing & Payments"))
        nova_cust = user_map.get((2, "customer@nova.demo"))
        nova_agent = user_map.get((2, "agent@nova.demo"))
        nova_card = dept_map.get((2, "Card Operations"))

        if acme_cust and acme_agent and acme_billing:
            cur.execute(
                """
                INSERT INTO Tickets (
                    company_id, ticket_code, customer_id, department_id, assigned_agent_id,
                    subject, description, category, priority, status, is_ai_verified,
                    resolution_summary, resolved_at
                )
                VALUES (
                    1, 'ACME-DEMO1001', %s, %s, %s,
                    'Charged twice on checkout payment',
                    'My debit card was charged twice for order 44819 after checkout timed out.',
                    'Billing & Payments', 'High', 'Resolved', TRUE,
                    'Confirmed duplicate authorization hold; released extra charge with customer.',
                    NOW() - INTERVAL '1 day'
                )
                ON CONFLICT (company_id, ticket_code) DO NOTHING
                """,
                (acme_cust, acme_billing, acme_agent),
            )

        if nova_cust and nova_agent and nova_card:
            cur.execute(
                """
                INSERT INTO Tickets (
                    company_id, ticket_code, customer_id, department_id, assigned_agent_id,
                    subject, description, category, priority, status, is_ai_verified
                )
                VALUES (
                    2, 'NOVA-DEMO2001', %s, %s, %s,
                    'Card declined despite active balance',
                    'My Nova corporate card was declined twice at a merchant terminal today.',
                    'Billing & Payments', 'High', 'In Progress', TRUE
                )
                ON CONFLICT (company_id, ticket_code) DO NOTHING
                """,
                (nova_cust, nova_card, nova_agent),
            )

    conn.commit()


def main(seed: bool = False) -> None:
    app = create_app()
    with app.app_context():
        conn = get_db_connection()
        try:
            apply_sql_file(conn, ROOT_DIR / "database" / "schema.sql")
            if seed:
                apply_sql_file(conn, ROOT_DIR / "database" / "seed.sql")
                seed_demo_users_and_tickets(conn)
        finally:
            conn.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initialize Neon PostgreSQL schema and optional demo seed data.")
    parser.add_argument("--seed", action="store_true", help="Load fictional demonstration seed data.")
    args = parser.parse_args()
    main(seed=args.seed)
