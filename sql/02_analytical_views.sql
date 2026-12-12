-- =============================================================================
-- VIEW 1: EXECUTIVE KPI SUMMARY BY PAYER PLAN
-- Tracks Clean Claim Rate, Preventable Denial Rate, and Net Revenue Leakage
-- =============================================================================
CREATE VIEW vw_executive_kpi_summary AS
SELECT
    f.payer_plan,
    COUNT(*) AS total_claim_lines,
    COUNT(DISTINCT f.claim_id) AS total_claims,
    SUM(f.billed_amount) AS total_billed_usd,
    SUM(f.paid_amount) AS total_paid_usd,
    SUM(f.denied_amount) AS total_denied_usd,
    SUM(f.recovered_amount) AS total_recovered_usd,
    SUM(f.denied_amount) - SUM(f.recovered_amount) AS net_revenue_leakage_usd,
    ROUND(
        100.0 * SUM(CASE WHEN f.claim_status = 'Paid' THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS clean_claim_rate_pct,
    ROUND(
        100.0 * SUM(CASE WHEN d.is_preventable = TRUE THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS preventable_denial_rate_pct,
    ROUND(
        100.0 * SUM(f.recovered_amount) / NULLIF(SUM(f.denied_amount), 0),
        2
    ) AS appeal_recovery_yield_pct,
    ROUND(AVG(f.adjudication_tat_days), 1) AS avg_adjudication_tat_days
FROM fact_claims f
JOIN dim_denial_codes d ON f.carc_code = d.carc_code
GROUP BY f.payer_plan;


-- =============================================================================
-- VIEW 2: FIRST-PASS RESOLUTION RATE (FPRR) MONTHLY TREND
-- Isolates Original Claims (Frequency Code '1') paid without denial on first pass
-- =============================================================================
CREATE VIEW vw_first_pass_resolution_monthly AS
SELECT
    SUBSTR(CAST(f.service_date AS CHAR(10)), 1, 7) AS service_month,
    f.payer_plan,
    COUNT(*) AS original_claim_lines,
    SUM(CASE WHEN f.claim_status = 'Paid' THEN 1 ELSE 0 END) AS first_pass_paid_lines,
    SUM(CASE WHEN f.claim_status = 'Denied' THEN 1 ELSE 0 END) AS first_pass_denied_lines,
    ROUND(
        100.0 * SUM(CASE WHEN f.claim_status = 'Paid' THEN 1 ELSE 0 END) / COUNT(*),
        2
    ) AS first_pass_resolution_rate_pct,
    ROUND(AVG(f.submission_lag_days), 1) AS avg_submission_lag_days
FROM fact_claims f
WHERE f.claim_frequency_code = '1'
GROUP BY SUBSTR(CAST(f.service_date AS CHAR(10)), 1, 7), f.payer_plan;


-- =============================================================================
-- VIEW 3: PREVENTABLE DENIAL ROOT-CAUSE MATRIX BY CARC & CPT/MODIFIER
-- Pinpoints exact coding/bundling bottlenecks (e.g., missing Modifier 25/59)
-- =============================================================================
CREATE VIEW vw_denial_root_cause_carc_cpt AS
SELECT
    d.carc_code,
    d.rarc_code,
    d.denial_category,
    d.denial_description,
    p.service_category,
    f.cpt_code,
    p.cpt_description,
    COALESCE(f.modifier, 'NONE') AS billed_modifier,
    p.expected_modifier,
    COUNT(*) AS denied_line_count,
    SUM(f.denied_amount) AS total_denied_usd,
    SUM(f.recovered_amount) AS total_recovered_usd,
    ROUND(
        100.0 * SUM(CASE WHEN f.appeal_outcome = 'Overturned - Paid' THEN 1 ELSE 0 END)
        / NULLIF(SUM(CASE WHEN f.appeal_status = 'Appealed' THEN 1 ELSE 0 END), 0),
        2
    ) AS historical_overturn_rate_pct,
    ROUND(AVG(f.appeal_tat_days), 1) AS avg_appeal_tat_days
FROM fact_claims f
JOIN dim_denial_codes d ON f.carc_code = d.carc_code
JOIN dim_procedures p ON f.cpt_code = p.cpt_code
WHERE d.is_preventable = TRUE
GROUP BY
    d.carc_code,
    d.rarc_code,
    d.denial_category,
    d.denial_description,
    p.service_category,
    f.cpt_code,
    p.cpt_description,
    COALESCE(f.modifier, 'NONE'),
    p.expected_modifier;


-- =============================================================================
-- VIEW 4: PROVIDER ESCALATION PRIORITY QUEUE
-- Ranks actionable unappealed/upheld denials by expected recoverable value
-- =============================================================================
CREATE VIEW vw_provider_escalation_queue AS
SELECT
    f.claim_line_id,
    f.claim_id,
    f.claim_frequency_code,
    pr.provider_id,
    pr.provider_name,
    pr.specialty,
    pr.network_status,
    f.payer_plan,
    f.service_date,
    f.adjudication_date,
    f.cpt_code,
    COALESCE(f.modifier, 'MISSING') AS modifier_used,
    p.expected_modifier,
    f.carc_code,
    d.denial_category,
    f.denied_amount,
    d.base_overturn_probability,
    ROUND(f.expected_allowed_amount * d.base_overturn_probability, 2) AS expected_recovery_value_usd,
    CASE
        WHEN f.expected_allowed_amount * d.base_overturn_probability >= 300 THEN 'P1 - Immediate Escalation'
        WHEN f.expected_allowed_amount * d.base_overturn_probability >= 100 THEN 'P2 - Standard Appeal'
        ELSE 'P3 - Batch Review'
    END AS escalation_priority_tier,
    f.appeal_status
FROM fact_claims f
JOIN dim_providers pr ON f.provider_id = pr.provider_id
JOIN dim_procedures p ON f.cpt_code = p.cpt_code
JOIN dim_denial_codes d ON f.carc_code = d.carc_code
WHERE d.is_preventable = TRUE
  AND f.appeal_status = 'Written Off (Unappealed)';
