# QuerySense AI — Shared Interface Contracts (`docs/interfaces.md`)

> **Governance Rule (SRS Section 10 & IR-4):** No team member shall invent shared fields or modify another module's contract without team coordination and updating this document.

## 1. Standard API Response Envelope

All REST JSON endpoints under `/api/v1/` return a consistent envelope:

```json
{
  "success": true,
  "data": {},
  "error": null,
  "meta": {}
}
```

Error responses:

```json
{
  "success": false,
  "data": null,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Human-readable description",
    "details": {}
  }
}
```

## 2. REST API Endpoints (`/api/v1`)

| Domain | Method & Path | Role(s) | Purpose |
|---|---|---|---|
| Health | `GET /api/v1/health` | Public | Application health & DB/ML availability status |
| Auth | `POST /api/v1/auth/register-company` | Public | Register tenant company + initial Company Admin |
| Auth | `POST /api/v1/auth/register` | Public | Customer self-registration within a tenant |
| Auth | `POST /api/v1/auth/login` | Public | Authenticate user & establish session |
| Auth | `POST /api/v1/auth/logout` | Authenticated | End session |
| Companies | `GET/PATCH /api/v1/companies/current` | Company Admin | View/update company profile & branding |
| Super Admin | `GET/PATCH /api/v1/platform/companies/<id>/status` | Super Admin | Activate or suspend company without viewing tickets |
| Departments | `GET/POST /api/v1/departments` | Company Admin, Manager | List/create departments |
| Departments | `POST /api/v1/departments/<id>/members` | Company Admin | Assign agents/managers to department |
| Tickets | `POST /api/v1/tickets` | Customer | Submit complaint; triggers AI advisory pipeline |
| Tickets | `GET /api/v1/tickets` | Customer, Agent, Manager, Admin | Tenant-scoped ticket list (customers see own only) |
| Tickets | `GET /api/v1/tickets/<ticket_id>` | Authorized Tenant User | Ticket detail + AI suggestions + history + SLA |
| Tickets | `PATCH /api/v1/tickets/<ticket_id>` | Agent, Manager | Update status, department, agent, corrected category/priority |
| Tickets | `POST /api/v1/tickets/<ticket_id>/responses` | Customer, Agent | Add customer/agent reply or agent-only internal note |
| Tickets | `POST /api/v1/tickets/<ticket_id>/resolve` | Agent, Manager | Submit resolution summary, mark Resolved, enqueue outbox emails |
| Tickets | `POST /api/v1/tickets/<ticket_id>/reopen` | Customer | Request reopening where company policy permits |
| KB | `GET/POST /api/v1/kb` | Public/Tenant/Admin | Browse public KB or create/manage KB entries |
| Feedback | `POST /api/v1/tickets/<ticket_id>/feedback` | Customer | Submit satisfaction rating (1-5) & written feedback |
| Analytics | `GET /api/v1/analytics/dashboard` | Manager, Company Admin | Real-time metrics from DB + CSV/PDF export |
| Notifications | `GET /api/v1/notifications/logs` | Company Admin | Inspect outbox & email delivery history |

## 3. Roles & Ticket Statuses (Enums)

- **Roles:** `super_admin`, `company_admin`, `department_manager`, `support_agent`, `customer`
- **Ticket Statuses (FR-2.3 & Section 7.3):**
  `New`, `Assigned`, `In Progress`, `Waiting for Customer`, `Escalated`, `Resolved`, `Closed`
- **Priority Levels (FR-3.7):**
  `Critical`, `High`, `Medium`, `Low`

## 4. ML Prediction Interface (`ml/predictor.py`)

Called by backend during ticket creation (non-blocking per FR-2.8):

```python
predict_category(text: str) -> dict
# Returns:
{
    "predicted_category": str | None,
    "confidence": float | None,       # 0.0 - 1.0
    "needs_manual_review": bool,      # True if uncertain or model unavailable
    "model_version": str,
    "status": "ok" | "uncertain" | "unavailable"
}
```

## 5. Support Services Contracts (`app/services/`)

- **Priority Service (`priority_service.suggest_priority`):**
  Input: `(company_id, subject, description, predicted_category)` -> Output: `{"suggested_priority": str, "matched_rule": str}`
- **Similarity Service (`similarity_service.find_similar_tickets`):**
  Input: `(company_id, text, limit=5, min_score=0.2)` -> Output: `list[{"ticket_id", "ticket_code", "subject", "status", "similarity_score", "disclaimer"}]`
- **KB Service (`kb_service.recommend_entries`):**
  Input: `(company_id, category, text, limit=3)` -> Output: `list[{"kb_id", "title", "category", "snippet", "relevance_score"}]`
- **Assignment Service (`assignment_service.suggest_assignment`):**
  Input: `(company_id, category)` -> Output: `{"department_id": int | None, "agent_id": int | None, "reason": str}`

## 6. SLA Rules & Defaults (Company-Configurable, FR-6.1)

Default illustrative targets (overridden per company in `SLAPolicies`):
- `Critical`: First response 15 min, Resolution 2 h
- `High`: First response 1 h, Resolution 8 h
- `Medium`: First response 4 h, Resolution 24 h
- `Low`: First response 24 h, Resolution 72 h

Initial calculation mode: 24x7 elapsed time (FR-6.6 business-hours & pause conditions documented for phased extension).

## 7. Email Outbox Event Payload (`NotificationOutbox`, DR-4, FR-5.x)

Every outbox row must include:
- `event_key` (unique idempotency key, e.g. `ticket_resolved:<ticket_id>:<recipient_type>:<recipient_email>`)
- `company_id`
- `ticket_id`
- `event_type` (`ticket_submitted`, `ticket_assigned`, `agent_replied`, `needs_info`, `ticket_escalated`, `ticket_overdue`, `ticket_resolved`, `ticket_closed`, `ticket_reopened`)
- `recipient_email`
- `recipient_type` (`customer` | `department` | `internal`)
- `payload_json` (JSON object with `ticket_code`, `subject`, `resolution_summary`, `department_name`, `agent_name`, `category`, `timestamp`, `feedback_url`)
- `status` (`pending` | `sent` | `failed`)
- `retry_count` (int)
