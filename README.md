# QuerySense AI

**Intelligent Multi-Company Customer Support and Query Management SaaS Platform**

QuerySense AI is a modular monolithic Flask web platform where multiple companies operate isolated customer-complaint support workspaces. It combines supervised machine learning (TF-IDF + Logistic Regression / Linear SVM), rule-based priority suggestion, historical similarity search, knowledge-base recommendations, SLA monitoring/escalation, and outbox-backed email notifications—while keeping human agents in control of final decisions.

## Core Principle

AI outputs are recommendations subject to human review. The system never autonomously performs consequential external actions such as refunds or financial changes.

## Technology Stack

- **Backend:** Python 3, Flask (modular monolith)
- **Database:** PostgreSQL / Neon DB (parameterized queries, tenant-scoped access)
- **Frontend:** HTML, CSS, JavaScript (Customer Portal, Agent Workspace, Admin Dashboard)
- **Machine Learning:** Pandas, NumPy, Scikit-learn, Joblib (TF-IDF + Logistic Regression baseline, Linear SVM comparison)
- **Email & Scheduling:** SMTP via database Notification Outbox and background workers

## Repository Structure

```text
QuerySense-AI/
├── app/                        # Flask modular monolith application
│   ├── __init__.py             # Application factory
│   ├── config.py               # Environment configuration loader
│   ├── extensions.py           # Shared DB/app helpers
│   ├── models/                 # Domain entity definitions
│   ├── repositories/           # Parameterized, tenant-isolated PostgreSQL data access
│   ├── routes/                 # Flask Blueprints (REST APIs & portal views)
│   ├── security/               # Password hashing, RBAC, tenant isolation, audit, validation
│   ├── services/               # Business services (ticket, priority, similarity, KB, SLA, email, analytics)
│   ├── static/                 # CSS & JavaScript assets
│   └── templates/              # HTML templates (auth, customer, agent, admin)
├── data/                       # Local dataset workspace (raw/processed gitignored)
├── database/                   # PostgreSQL (Neon DB) schema, migrations, and fictional seed data
├── docs/                       # SRS, interface contracts, dataset license, deployment checklist
├── ml/                         # Offline training, evaluation, and Joblib prediction interface
├── tests/                      # Unit, integration, tenant-isolation, and E2E tests
├── workers/                    # Background workers (email outbox & SLA escalation)
├── .env.example                # Environment configuration template
├── .gitignore                  # Excludes secrets, datasets, and build artifacts
├── requirements.txt            # Python dependencies
└── run.py                      # Application entry point
```

## Setup Instructions

1. **Clone the repository**
   ```bash
   git clone https://github.com/mrudhula727/QuerySense-AI.git
   cd QuerySense-AI
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your Neon PostgreSQL DATABASE_URL and SMTP credentials (never commit .env)
   ```

5. **Initialize Neon PostgreSQL database**
   - Create a Neon project/database and copy its connection string into `DATABASE_URL` in `.env`.
   - Apply `database/schema.sql` and optional fictional seed data from `database/seed.sql` (via Neon SQL Editor or `psql "$DATABASE_URL" -f database/schema.sql`).

6. **Run the application**
   ```bash
   python run.py
   ```

7. **Run background workers (separate terminals)**
   ```bash
   python -m workers.email_worker
   python -m workers.sla_worker
   ```

8. **Run tests**
   ```bash
   pytest
   ```

## Git Branching Workflow (SRS Section 11)

- `main`: Stable verified releases
- `dev`: Integration branch (PRs target `dev`)
- Feature branches:
  - `feature/ml-classification` — **G. Mrudhula** (AI/ML Lead & Technical Coordinator)
  - `feature/support-intelligence` — **S. Kalyani** (Support Intelligence & Workflow Automation Lead)
  - `feature/backend-workflow` — **V. Neelima** (Backend & SaaS Architecture Lead)
  - `feature/frontend-ui` — **P. Dhanasri** (Frontend & Dashboard Lead)
  - `feature/database-testing` — **Dinesh** (Database, Quality & Deployment Lead)

## Documentation

- [Software Requirements Specification (PDF)](docs/QuerySense%20AI%20%E2%80%93%20Software%20Requirements%20Specification.pdf)
- [Shared Interface Contracts](docs/interfaces.md)
- [Dataset & License Documentation](docs/dataset_license.md)
- [Deployment Checklist](docs/deployment_checklist.md)
