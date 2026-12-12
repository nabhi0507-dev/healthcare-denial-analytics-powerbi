-- =============================================================================
-- HEALTHCARE DENIAL & PAYMENT INTEGRITY WAREHOUSE SCHEMA
-- Compatible with PostgreSQL 14+ and MySQL 8.0+
-- =============================================================================

DROP VIEW IF EXISTS vw_provider_escalation_queue;
DROP VIEW IF EXISTS vw_denial_root_cause_carc_cpt;
DROP VIEW IF EXISTS vw_first_pass_resolution_monthly;
DROP VIEW IF EXISTS vw_executive_kpi_summary;

DROP TABLE IF EXISTS fact_claims;
DROP TABLE IF EXISTS dim_denial_codes;
DROP TABLE IF EXISTS dim_procedures;
DROP TABLE IF EXISTS dim_providers;

CREATE TABLE dim_providers (
    provider_id         VARCHAR(20) PRIMARY KEY,
    npi_masked          VARCHAR(15) NOT NULL,
    provider_name       VARCHAR(100) NOT NULL,
    specialty           VARCHAR(60) NOT NULL,
    taxonomy_code       VARCHAR(20) NOT NULL,
    state               CHAR(2) NOT NULL,
    network_status      VARCHAR(20) NOT NULL,
    coding_risk_score   DECIMAL(5, 3) NOT NULL
);

CREATE TABLE dim_procedures (
    cpt_code                    VARCHAR(10) PRIMARY KEY,
    cpt_description             VARCHAR(255) NOT NULL,
    service_category            VARCHAR(50) NOT NULL,
    standard_billed_rate        DECIMAL(10, 2) NOT NULL,
    medicare_benchmark_allowed  DECIMAL(10, 2) NOT NULL,
    common_icd10                VARCHAR(15) NOT NULL,
    expected_modifier           VARCHAR(5)
);

CREATE TABLE dim_denial_codes (
    carc_code                   VARCHAR(10) PRIMARY KEY,
    rarc_code                   VARCHAR(10) NOT NULL,
    denial_description          VARCHAR(255) NOT NULL,
    denial_category             VARCHAR(50) NOT NULL,
    is_preventable              BOOLEAN NOT NULL,
    base_overturn_probability   DECIMAL(5, 3) NOT NULL
);

CREATE TABLE fact_claims (
    claim_line_id           VARCHAR(25) PRIMARY KEY,
    claim_id                VARCHAR(20) NOT NULL,
    line_number             INT NOT NULL,
    claim_frequency_code    CHAR(1) NOT NULL,
    subscriber_id           VARCHAR(20) NOT NULL,
    provider_id             VARCHAR(20) NOT NULL,
    payer_plan              VARCHAR(50) NOT NULL,
    service_date            DATE NOT NULL,
    submission_date         DATE NOT NULL,
    adjudication_date       DATE NOT NULL,
    submission_lag_days     INT NOT NULL,
    adjudication_tat_days   INT NOT NULL,
    cpt_code                VARCHAR(10) NOT NULL,
    modifier                VARCHAR(5),
    icd10_primary           VARCHAR(15) NOT NULL,
    units                   INT NOT NULL,
    billed_amount           DECIMAL(12, 2) NOT NULL,
    expected_allowed_amount DECIMAL(12, 2) NOT NULL,
    allowed_amount          DECIMAL(12, 2) NOT NULL,
    contractual_adj_amount  DECIMAL(12, 2) NOT NULL,
    denied_amount           DECIMAL(12, 2) NOT NULL,
    paid_amount             DECIMAL(12, 2) NOT NULL,
    carc_code               VARCHAR(10) NOT NULL,
    rarc_code               VARCHAR(10) NOT NULL,
    claim_status            VARCHAR(15) NOT NULL,
    appeal_status           VARCHAR(30) NOT NULL,
    appeal_outcome          VARCHAR(30) NOT NULL,
    appeal_tat_days         INT,
    recovered_amount        DECIMAL(12, 2) NOT NULL DEFAULT 0.00,

    CONSTRAINT fk_claims_provider FOREIGN KEY (provider_id) REFERENCES dim_providers(provider_id),
    CONSTRAINT fk_claims_procedure FOREIGN KEY (cpt_code) REFERENCES dim_procedures(cpt_code),
    CONSTRAINT fk_claims_denial FOREIGN KEY (carc_code) REFERENCES dim_denial_codes(carc_code)
);

CREATE INDEX idx_fact_claims_service_date ON fact_claims(service_date);
CREATE INDEX idx_fact_claims_status_carc ON fact_claims(claim_status, carc_code);
CREATE INDEX idx_fact_claims_provider ON fact_claims(provider_id);
CREATE INDEX idx_fact_claims_payer ON fact_claims(payer_plan);
