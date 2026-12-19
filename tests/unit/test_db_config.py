"""Unit tests for PostgreSQL / Neon DB configuration helpers."""

from app.extensions import build_pg_conninfo


def test_build_pg_conninfo_adds_sslmode_for_neon_url():
    """Neon connection URLs without sslmode should default to sslmode=require."""
    cfg = {
        "DATABASE_URL": "postgresql://user:pass@ep-cool-sky.us-east-2.aws.neon.tech/neondb",
    }
    conninfo = build_pg_conninfo(cfg)
    assert conninfo.endswith("?sslmode=require")


def test_build_pg_conninfo_preserves_existing_sslmode():
    """Explicit sslmode query parameter in DATABASE_URL should be preserved."""
    url = "postgresql://user:pass@ep-cool-sky.us-east-2.aws.neon.tech/neondb?sslmode=require"
    assert build_pg_conninfo({"DATABASE_URL": url}) == url


def test_build_pg_conninfo_from_discrete_fields():
    """Discrete DB settings should produce a valid libpq conninfo string."""
    cfg = {
        "DATABASE_URL": "",
        "DB_HOST": "localhost",
        "DB_PORT": 5432,
        "DB_NAME": "querysense_ai",
        "DB_USER": "postgres",
        "DB_PASSWORD": "secret",
        "DB_SSLMODE": "prefer",
    }
    conninfo = build_pg_conninfo(cfg)
    assert "host=localhost" in conninfo
    assert "port=5432" in conninfo
    assert "dbname=querysense_ai" in conninfo
    assert "sslmode=prefer" in conninfo
