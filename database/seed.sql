-- Fictional Demonstration Seed Data ONLY (SRS 2.5, NFR-14)
-- Two independent demo tenants to verify multi-company isolation (SRS Acceptance Criteria #1 & #2).

INSERT IGNORE INTO Companies (id, tenant_code, name, status) VALUES
(1, 'ACME', 'Acme Retail Solutions (Demo)', 'active'),
(2, 'NOVA', 'Nova FinServe (Demo)', 'active');

INSERT IGNORE INTO Departments (company_id, name, description) VALUES
(1, 'Billing & Payments', 'Handles payment failures, invoices, and refund inquiries'),
(1, 'Order Delivery', 'Handles shipping delays and order tracking'),
(2, 'Card Operations', 'Handles card disputes and transaction issues'),
(2, 'Account Security', 'Handles login and account access issues');
