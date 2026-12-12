# Healthcare Payment Integrity & Denial Root-Cause Analytics

An end-to-end US healthcare revenue cycle and payment integrity analytics pipeline built with **Python**, **SQL (PostgreSQL / MySQL)**, and **Power BI**. This project models real-world payer/provider claims adjudication workflows—separating contractual write-offs from preventable denials, identifying National Correct Coding Initiative (NCCI) modifier bottlenecks, and prioritizing unappealed denials by expected recovery value.

![Data Privacy](https://img.shields.io/badge/Data_Privacy-Synthetic_Dataset_%7C_No_PHI-brightgreen)
![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![SQL](https://img.shields.io/badge/SQL-PostgreSQL_%7C_MySQL-orange)
![Power BI](https://img.shields.io/badge/Power_BI-Star_Schema_%26_DAX-yellow)

---

## Business Problem & Domain Context

Healthcare payers and provider revenue cycle teams lose significant revenue to preventable claim denials and unworked appeal backlogs. Standard reporting often lumps routine contractual adjustments (`CO-45`) together with actionable coding, bundling, and submission errors (`CO-97`, `CO-4`, `CO-16`, `CO-29`), obscuring true revenue leakage.

This analytics solution addresses three operational bottlenecks:
1. **True Leakage Isolation:** Separates unavoidable fee-schedule adjustments from preventable denials to measure genuine First-Pass Resolution Rate (FPRR) and net revenue leakage.
2. **Coding & Modifier Root-Cause Diagnostics:** Pinpoints specific CPT/Modifier combinations driving NCCI bundling denials (e.g., E&M visits billed without Modifier `25` or diagnostic procedures missing Modifier `59`).
3. **Recovery-Weighted Escalation Queue:** Ranks unappealed denials by expected recovery value (`Expected Allowed × Historical Overturn Probability`) so escalation specialists work high-yield claims before timely filing windows expire.

---

## Dashboard Preview

### 1. Executive Revenue Leakage Overview
<img width="952" height="543" alt="Executive Revenue Leakage Overview" src="https://github.com/user-attachments/assets/fe24eeec-4419-4b5d-b5ee-92051d3fd90a" />

### 2. Denial Root-Cause & CPT/Modifier Analysis
<img width="952" height="543" alt="Denial Root-Cause and CPT Modifier Analysis" src="https://github.com/user-attachments/assets/6eb6da57-f4fa-441f-898e-36707e344b9b" />

### 3. Payer & Specialty Denial Breakdown
<img width="952" height="543" alt="Payer and Specialty Denial Breakdown" src="https://github.com/user-attachments/assets/aac869d3-6995-4f54-98fd-ce7559972659" />

### 4. Provider Escalation Priority Queue
<img width="952" height="543" alt="Provider Escalation Priority Queue" src="https://github.com/user-attachments/assets/f4b32732-496a-4c0b-b7d1-ff5acef420a1" />

---

## System Architecture

```text
[Python Synthetic Generator] ──▶ [Normalized CSVs (25k Lines)] ──▶ [SQL Star Schema & Views] ──▶ [Power BI Dashboard]
   01_generate_claims_data.py        fact_claims & 3 dims            FPRR, CARC/CPT, Queue         Executive, Root-Cause, Queue







#REPOSITORY STRUCTURE
healthcare-denial-analytics-powerbi/
├── dim_denial_codes.csv              # X12 CARC/RARC denial category dimension
├── dim_procedures.csv                # CPT/HCPCS benchmark rates & expected modifiers
├── dim_providers.csv                 # Provider specialty, taxonomy & network status
├── fact_claims.csv                   # 25,000 simulated EDI 837/835-style claim lines
├── notebooks/
│   └── 01_generate_claims_data.py    # Reproducible synthetic claims generator
├── sql/
│   ├── 01_schema.sql                 # Star-schema DDL, foreign keys, and indexes
│   └── 02_analytical_views.sql       # Analytical views for FPRR, CARC/CPT, and Escalations
└── README.md
