-- QuerySense AI MySQL Schema (SRS Section 6 Data Requirements, NFR-10, DR-1 to DR-4)
-- Owner: Dinesh (Database, Quality and Deployment Lead)

CREATE TABLE IF NOT EXISTS Companies (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    tenant_code VARCHAR(32) NOT NULL UNIQUE,
    name VARCHAR(150) NOT NULL,
    status ENUM('active', 'suspended') NOT NULL DEFAULT 'active',
    allow_reopen BOOLEAN NOT NULL DEFAULT TRUE,
    branding_json JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Users (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NULL,
    full_name VARCHAR(150) NOT NULL,
    email VARCHAR(190) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role ENUM('super_admin', 'company_admin', 'department_manager', 'support_agent', 'customer') NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_users_company_email (company_id, email),
    INDEX idx_users_company_role (company_id, role),
    CONSTRAINT fk_users_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Departments (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    name VARCHAR(120) NOT NULL,
    description VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_dept_company_name (company_id, name),
    CONSTRAINT fk_dept_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS DepartmentMembers (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    department_id BIGINT NOT NULL,
    user_id BIGINT NOT NULL,
    member_role ENUM('manager', 'agent') NOT NULL DEFAULT 'agent',
    UNIQUE KEY uq_dept_member (department_id, user_id),
    INDEX idx_dept_members_company (company_id),
    CONSTRAINT fk_dm_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_dm_department FOREIGN KEY (department_id) REFERENCES Departments(id) ON DELETE CASCADE,
    CONSTRAINT fk_dm_user FOREIGN KEY (user_id) REFERENCES Users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Tickets (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_code VARCHAR(40) NOT NULL,
    customer_id BIGINT NOT NULL,
    department_id BIGINT NULL,
    assigned_agent_id BIGINT NULL,
    subject VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    category VARCHAR(100) NULL,
    priority ENUM('Critical', 'High', 'Medium', 'Low') NOT NULL DEFAULT 'Medium',
    status ENUM('New', 'Assigned', 'In Progress', 'Waiting for Customer', 'Escalated', 'Resolved', 'Closed') NOT NULL DEFAULT 'New',
    resolution_summary TEXT NULL,
    first_response_due_at DATETIME NULL,
    resolution_due_at DATETIME NULL,
    resolved_at DATETIME NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_ticket_code (company_id, ticket_code),
    INDEX idx_tickets_company_status (company_id, status),
    INDEX idx_tickets_company_agent (company_id, assigned_agent_id),
    CONSTRAINT fk_tickets_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_tickets_customer FOREIGN KEY (customer_id) REFERENCES Users(id),
    CONSTRAINT fk_tickets_department FOREIGN KEY (department_id) REFERENCES Departments(id),
    CONSTRAINT fk_tickets_agent FOREIGN KEY (assigned_agent_id) REFERENCES Users(id)
);

CREATE TABLE IF NOT EXISTS TicketHistory (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    changed_by_user_id BIGINT NULL,
    field_name VARCHAR(80) NOT NULL,
    old_value VARCHAR(255) NULL,
    new_value VARCHAR(255) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_history_ticket (company_id, ticket_id),
    CONSTRAINT fk_history_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_history_ticket FOREIGN KEY (ticket_id) REFERENCES Tickets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS TicketResponses (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    author_user_id BIGINT NOT NULL,
    body TEXT NOT NULL,
    is_internal_note BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_responses_ticket (company_id, ticket_id),
    CONSTRAINT fk_resp_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_resp_ticket FOREIGN KEY (ticket_id) REFERENCES Tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_resp_author FOREIGN KEY (author_user_id) REFERENCES Users(id)
);

CREATE TABLE IF NOT EXISTS Predictions (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    predicted_category VARCHAR(100) NULL,
    confidence DECIMAL(5,4) NULL,
    needs_manual_review BOOLEAN NOT NULL DEFAULT FALSE,
    suggested_priority ENUM('Critical', 'High', 'Medium', 'Low') NULL,
    corrected_category VARCHAR(100) NULL,
    corrected_priority ENUM('Critical', 'High', 'Medium', 'Low') NULL,
    reviewed_by_user_id BIGINT NULL,
    model_version VARCHAR(100) NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_pred_ticket (company_id, ticket_id),
    CONSTRAINT fk_pred_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_pred_ticket FOREIGN KEY (ticket_id) REFERENCES Tickets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS KnowledgeBase (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    title VARCHAR(200) NOT NULL,
    category VARCHAR(100) NULL,
    content TEXT NOT NULL,
    is_public BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_kb_company_cat (company_id, category),
    CONSTRAINT fk_kb_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Feedback (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    customer_id BIGINT NOT NULL,
    rating TINYINT NOT NULL,
    comments TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE KEY uq_feedback_ticket (ticket_id),
    INDEX idx_feedback_company (company_id),
    CONSTRAINT fk_fb_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_fb_ticket FOREIGN KEY (ticket_id) REFERENCES Tickets(id) ON DELETE CASCADE,
    CONSTRAINT fk_fb_customer FOREIGN KEY (customer_id) REFERENCES Users(id)
);

CREATE TABLE IF NOT EXISTS SLAPolicies (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    priority ENUM('Critical', 'High', 'Medium', 'Low') NOT NULL,
    first_response_minutes INT NOT NULL,
    resolution_minutes INT NOT NULL,
    UNIQUE KEY uq_sla_company_priority (company_id, priority),
    CONSTRAINT fk_sla_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS Escalations (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NOT NULL,
    reason VARCHAR(255) NOT NULL,
    escalated_to_user_id BIGINT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_esc_ticket (company_id, ticket_id),
    CONSTRAINT fk_esc_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE,
    CONSTRAINT fk_esc_ticket FOREIGN KEY (ticket_id) REFERENCES Tickets(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS NotificationOutbox (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    event_key VARCHAR(190) NOT NULL UNIQUE,
    company_id BIGINT NOT NULL,
    ticket_id BIGINT NULL,
    event_type VARCHAR(64) NOT NULL,
    recipient_email VARCHAR(190) NOT NULL,
    recipient_type ENUM('customer', 'department', 'internal') NOT NULL,
    payload_json JSON NOT NULL,
    status ENUM('pending', 'sent', 'failed') NOT NULL DEFAULT 'pending',
    retry_count INT NOT NULL DEFAULT 0,
    last_error TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_outbox_status (status, created_at),
    CONSTRAINT fk_outbox_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS EmailLogs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    outbox_id BIGINT NOT NULL,
    company_id BIGINT NOT NULL,
    attempt_number INT NOT NULL,
    delivery_status ENUM('sent', 'failed') NOT NULL,
    error_message TEXT NULL,
    attempted_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_email_logs_company (company_id, attempted_at),
    CONSTRAINT fk_elog_outbox FOREIGN KEY (outbox_id) REFERENCES NotificationOutbox(id) ON DELETE CASCADE,
    CONSTRAINT fk_elog_company FOREIGN KEY (company_id) REFERENCES Companies(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS AuditLogs (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    company_id BIGINT NULL,
    actor_user_id BIGINT NULL,
    action VARCHAR(120) NOT NULL,
    entity_type VARCHAR(80) NOT NULL,
    entity_id VARCHAR(64) NULL,
    metadata_json JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_audit_company_time (company_id, created_at)
);
