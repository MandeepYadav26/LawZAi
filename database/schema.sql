-- LowZAI Relational Database Schema (MySQL 8.0+)
-- Covers all 11 core entities defined in the LowZAI Architecture.

CREATE DATABASE IF NOT EXISTS lowzai_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE lowzai_db;

-- 1. Users
CREATE TABLE IF NOT EXISTS users (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    full_name VARCHAR(120) NOT NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    preferred_language VARCHAR(32) NOT NULL DEFAULT 'en',
    role ENUM('citizen', 'researcher', 'admin') NOT NULL DEFAULT 'citizen',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    INDEX idx_users_email (email)
) ENGINE=InnoDB;

-- 2. Jurisdictions (Central & State/UT applicability)
CREATE TABLE IF NOT EXISTS jurisdictions (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(16) NOT NULL UNIQUE,
    name VARCHAR(100) NOT NULL,
    level ENUM('central', 'state', 'union_territory') NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- 3. Categories (Module A Traffic sub-categories & Module B 20 Legal Categories)
CREATE TABLE IF NOT EXISTS categories (
    id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    module ENUM('traffic_law', 'indian_law') NOT NULL,
    slug VARCHAR(80) NOT NULL UNIQUE,
    name VARCHAR(120) NOT NULL,
    description TEXT NULL,
    display_order INT NOT NULL DEFAULT 0,
    parent_id INT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_categories_parent
        FOREIGN KEY (parent_id) REFERENCES categories(id) ON DELETE SET NULL,
    INDEX idx_categories_module (module)
) ENGINE=InnoDB;

-- 4. Sources (Official Government Document References)
CREATE TABLE IF NOT EXISTS sources (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    authority VARCHAR(160) NOT NULL,
    source_type ENUM('act', 'rules', 'notification', 'judgment', 'portal', 'guideline') NOT NULL,
    official_url VARCHAR(500) NOT NULL,
    document_hash VARCHAR(128) NULL,
    last_verified DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_sources_authority (authority)
) ENGINE=InnoDB;

-- 5. Acts (Indian Legislation)
CREATE TABLE IF NOT EXISTS acts (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    short_title VARCHAR(100) NULL,
    act_number VARCHAR(64) NULL,
    enactment_year SMALLINT UNSIGNED NULL,
    enforcement_date DATE NULL,
    status ENUM('in_force', 'partially_repealed', 'repealed', 'replaced') NOT NULL DEFAULT 'in_force',
    replaced_by_act_id BIGINT UNSIGNED NULL,
    category_id INT UNSIGNED NULL,
    jurisdiction_id INT UNSIGNED NOT NULL,
    source_id BIGINT UNSIGNED NULL,
    summary TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_acts_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    CONSTRAINT fk_acts_jurisdiction FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id),
    CONSTRAINT fk_acts_source FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE SET NULL,
    CONSTRAINT fk_acts_replaced_by FOREIGN KEY (replaced_by_act_id) REFERENCES acts(id) ON DELETE SET NULL,
    INDEX idx_acts_title (title),
    INDEX idx_acts_short_title (short_title)
) ENGINE=InnoDB;

-- 6. Sections (Legal Sections & Rules)
CREATE TABLE IF NOT EXISTS sections (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    act_id BIGINT UNSIGNED NOT NULL,
    category_id INT UNSIGNED NULL,
    jurisdiction_id INT UNSIGNED NOT NULL,
    section_number VARCHAR(64) NOT NULL,
    title VARCHAR(255) NOT NULL,
    plain_summary TEXT NOT NULL,
    legal_text LONGTEXT NOT NULL,
    exceptions_text TEXT NULL,
    vehicle_type VARCHAR(64) NULL,
    source_id BIGINT UNSIGNED NULL,
    last_verified DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_sections_act FOREIGN KEY (act_id) REFERENCES acts(id) ON DELETE CASCADE,
    CONSTRAINT fk_sections_category FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE SET NULL,
    CONSTRAINT fk_sections_jurisdiction FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id),
    CONSTRAINT fk_sections_source FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE SET NULL,
    UNIQUE KEY uq_act_section_jurisdiction (act_id, section_number, jurisdiction_id),
    INDEX idx_sections_number (section_number),
    FULLTEXT INDEX ft_sections_text (title, plain_summary, legal_text)
) ENGINE=InnoDB;

-- 7. Subsections (Detailed Clauses)
CREATE TABLE IF NOT EXISTS subsections (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    section_id BIGINT UNSIGNED NOT NULL,
    subsection_label VARCHAR(32) NOT NULL,
    clause_text LONGTEXT NOT NULL,
    plain_explanation TEXT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_subsections_section FOREIGN KEY (section_id) REFERENCES sections(id) ON DELETE CASCADE,
    INDEX idx_subsections_section (section_id)
) ENGINE=InnoDB;

-- 8. Penalties (Fine & Punishment Information)
CREATE TABLE IF NOT EXISTS penalties (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    section_id BIGINT UNSIGNED NOT NULL,
    jurisdiction_id INT UNSIGNED NOT NULL,
    offense_description VARCHAR(255) NOT NULL,
    vehicle_class VARCHAR(80) NOT NULL DEFAULT 'All',
    first_offense_fine_inr VARCHAR(120) NULL,
    subsequent_offense_fine_inr VARCHAR(120) NULL,
    imprisonment_term VARCHAR(160) NULL,
    license_action VARCHAR(160) NULL,
    is_compoundable BOOLEAN NULL,
    notes TEXT NULL,
    last_verified DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_penalties_section FOREIGN KEY (section_id) REFERENCES sections(id) ON DELETE CASCADE,
    CONSTRAINT fk_penalties_jurisdiction FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id),
    INDEX idx_penalties_section (section_id)
) ENGINE=InnoDB;

-- 9. Amendments (Statutory Amendment History)
CREATE TABLE IF NOT EXISTS amendments (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    act_id BIGINT UNSIGNED NOT NULL,
    section_id BIGINT UNSIGNED NULL,
    amendment_title VARCHAR(255) NOT NULL,
    effective_date DATE NULL,
    summary TEXT NOT NULL,
    source_id BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_amendments_act FOREIGN KEY (act_id) REFERENCES acts(id) ON DELETE CASCADE,
    CONSTRAINT fk_amendments_section FOREIGN KEY (section_id) REFERENCES sections(id) ON DELETE SET NULL,
    CONSTRAINT fk_amendments_source FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- 10. Notifications (Government Notifications & Landmark Judgments)
CREATE TABLE IF NOT EXISTS notifications (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    reference_number VARCHAR(120) NULL,
    issuing_body VARCHAR(160) NOT NULL,
    notification_type ENUM('gazette', 'morth_circular', 'state_notification', 'sc_judgment', 'hc_judgment') NOT NULL,
    issued_date DATE NULL,
    jurisdiction_id INT UNSIGNED NOT NULL,
    act_id BIGINT UNSIGNED NULL,
    section_id BIGINT UNSIGNED NULL,
    summary TEXT NOT NULL,
    source_id BIGINT UNSIGNED NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_notifications_jurisdiction FOREIGN KEY (jurisdiction_id) REFERENCES jurisdictions(id),
    CONSTRAINT fk_notifications_act FOREIGN KEY (act_id) REFERENCES acts(id) ON DELETE SET NULL,
    CONSTRAINT fk_notifications_section FOREIGN KEY (section_id) REFERENCES sections(id) ON DELETE SET NULL,
    CONSTRAINT fk_notifications_source FOREIGN KEY (source_id) REFERENCES sources(id) ON DELETE SET NULL,
    INDEX idx_notifications_type (notification_type)
) ENGINE=InnoDB;

-- 11. Chat History (User Conversations & Cited Sources)
CREATE TABLE IF NOT EXISTS chat_history (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id BIGINT UNSIGNED NULL,
    session_id VARCHAR(64) NOT NULL,
    query_text TEXT NOT NULL,
    normalized_query TEXT NULL,
    detected_module VARCHAR(32) NULL,
    detected_category VARCHAR(80) NULL,
    jurisdiction_code VARCHAR(16) NOT NULL DEFAULT 'IN',
    response_json JSON NOT NULL,
    cited_section_ids JSON NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_chat_user_session (user_id, session_id),
    INDEX idx_chat_created (created_at)
) ENGINE=InnoDB;
