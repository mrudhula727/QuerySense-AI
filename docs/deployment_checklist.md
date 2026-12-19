# QuerySense AI — Deployment & Demo Verification Checklist

> **Owner:** Dinesh (Database, Quality & Deployment Lead)

## Pre-Deployment Security & Config (SRS 2.5, NFR-1 to NFR-6, NFR-15)

- [ ] `.env` created from `.env.example` and excluded from Git
- [ ] Strong `SECRET_KEY` configured
- [ ] Least-privilege Neon PostgreSQL role / credentials configured in `.env`
- [ ] SMTP credentials configured outside source code
- [ ] Only fictional demonstration data loaded (no real customer records)

## Database & ML Readiness

- [ ] `database/schema.sql` applied cleanly with all foreign keys and indexes
- [ ] `database/seed.sql` applied for multi-company demo (at least 2 isolated companies)
- [ ] Trained Joblib pipeline placed at `ML_MODEL_PATH` (or fallback manual-review path verified)

## Acceptance Criteria Smoke Test (SRS Section 8)

- [ ] Two companies operate independent workspaces
- [ ] Cross-tenant access attempts denied (`403` / `404`)
- [ ] Customer complaint submission returns unique ticket ID
- [ ] ML classification, priority suggestion, similar complaints, KB recommendation, and department suggestion render separately as AI suggestions
- [ ] Agent review/override, response, internal note, and resolution workflow succeed
- [ ] Resolution outbox events processed by `workers/email_worker.py` and logged
- [ ] Overdue SLA detection and escalation demonstrated via `workers/sla_worker.py`
- [ ] Customer tracking & satisfaction feedback recorded
- [ ] Analytics dashboard reflects live PostgreSQL records
