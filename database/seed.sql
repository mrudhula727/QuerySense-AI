-- Fictional Demonstration Seed Data ONLY (SRS 2.5, NFR-14)
-- Two independent demo tenants to verify multi-company isolation (SRS Acceptance Criteria #1 & #2).

INSERT INTO Companies (id, tenant_code, name, status, allow_reopen) VALUES
(1, 'ACME', 'Acme Retail Solutions (Demo)', 'active', TRUE),
(2, 'NOVA', 'Nova FinServe (Demo)', 'active', TRUE)
ON CONFLICT (tenant_code) DO NOTHING;

SELECT setval(pg_get_serial_sequence('companies', 'id'), COALESCE((SELECT MAX(id) FROM Companies), 1), true);

INSERT INTO Departments (company_id, name, description) VALUES
(1, 'Billing & Payments', 'Handles payment failures, invoices, and refund inquiries'),
(1, 'Order Delivery', 'Handles shipping delays and order tracking'),
(1, 'Technical Support', 'Handles website, portal, and app errors'),
(2, 'Card Operations', 'Handles card disputes and transaction issues'),
(2, 'Account Security', 'Handles login, MFA, and account security issues')
ON CONFLICT (company_id, name) DO NOTHING;

INSERT INTO SLAPolicies (company_id, priority, first_response_minutes, resolution_minutes) VALUES
(1, 'Critical', 15, 120),
(1, 'High', 60, 480),
(1, 'Medium', 240, 1440),
(1, 'Low', 1440, 4320),
(2, 'Critical', 15, 120),
(2, 'High', 60, 480),
(2, 'Medium', 240, 1440),
(2, 'Low', 1440, 4320)
ON CONFLICT (company_id, priority) DO NOTHING;

INSERT INTO KnowledgeBase (company_id, title, category, content, is_public) VALUES
(1, 'Resolving Duplicate Card Charges', 'Billing & Payments', 'Verify pending authorization holds vs settled transactions. Pending holds clear automatically in 3-5 business days; settled duplicates require an agent refund review.', TRUE),
(1, 'Tracking Delayed Shipments', 'Order Delivery', 'Check carrier tracking updates and warehouse dispatch timestamps. Escalate packages stalled for more than 48 hours.', TRUE),
(1, 'Resetting Account Password & Login Errors', 'Account & Login', 'Clear browser cookies, verify registered email address, and trigger a password reset link.', TRUE),
(2, 'Handling Unauthorized Card Alerts', 'Security & Fraud', 'Freeze the affected card immediately upon customer confirmation, verify recent merchant logs, and escalate to the Security Team.', FALSE),
(2, 'Refund Processing Timelines', 'Refund & Cancellation', 'Approved cancellations reflect on statements within 5-7 business days depending on the issuing bank.', TRUE)
ON CONFLICT DO NOTHING;
