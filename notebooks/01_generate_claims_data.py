import hashlib
import os
from datetime import datetime, timedelta
import numpy as np
import pandas as pd

# ==============================================================================
# CONFIGURATION
# ==============================================================================
NUM_CLAIM_LINES = 25000
NUM_PROVIDERS = 120
START_DATE = datetime(2025, 1, 1)
END_DATE = datetime(2026, 6, 30)
OUTPUT_DIR = "synthetic_claims_data"
RANDOM_SEED = 42

np.random.seed(RANDOM_SEED)


def hash_id(prefix: str, raw_val: int) -> str:
    """Creates HIPAA-safe hashed identifiers."""
    digest = hashlib.sha256(f"{prefix}_{raw_val}".encode()).hexdigest()[:10].upper()
    return f"{prefix}-{digest}"


# ==============================================================================
# 1. DIMENSION: PROVIDERS (dim_providers.csv)
# ==============================================================================
def build_dim_providers(n: int) -> pd.DataFrame:
    specialties = [
        ("Internal Medicine", "207R00000X", 0.22),
        ("Orthopedic Surgery", "207X00000X", 0.14),
        ("Cardiology", "207RC0000X", 0.14),
        ("Emergency Medicine", "207P00000X", 0.12),
        ("Radiology", "2085R0202X", 0.12),
        ("General Surgery", "208600000X", 0.10),
        ("Dermatology", "207N00000X", 0.08),
        ("Gastroenterology", "207RG0100X", 0.08),
    ]
    states = ["TX", "CA", "FL", "NY", "IL", "OH", "GA", "NC", "PA", "MI"]
    network_statuses = ["In-Network", "Out-of-Network"]

    spec_names = [s[0] for s in specialties]
    spec_taxonomies = {s[0]: s[1] for s in specialties}
    spec_probs = [s[2] for s in specialties]

    chosen_specs = np.random.choice(spec_names, size=n, p=spec_probs)
    chosen_states = np.random.choice(states, size=n)
    chosen_network = np.random.choice(network_statuses, size=n, p=[0.82, 0.18])

    # Assign a realistic baseline billing error propensity per provider
    error_propensity = np.round(np.random.beta(2, 8, size=n), 3)

    rows = []
    for i in range(1, n + 1):
        spec = chosen_specs[i - 1]
        rows.append(
            {
                "provider_id": f"PRV-{1000 + i}",
                "npi_masked": f"1{np.random.randint(10000000, 99999999)}X",
                "provider_name": f"{chosen_states[i - 1]} {spec.split()[0]} Group #{i}",
                "specialty": spec,
                "taxonomy_code": spec_taxonomies[spec],
                "state": chosen_states[i - 1],
                "network_status": chosen_network[i - 1],
                "coding_risk_score": error_propensity[i - 1],
            }
        )
    return pd.DataFrame(rows)


# ==============================================================================
# 2. DIMENSION: PROCEDURES & ICD-10 PAIRS (dim_procedures.csv)
# ==============================================================================
def build_dim_procedures() -> pd.DataFrame:
    procedures = [
        ("99213", "Office outpatient visit, established, low-mod", "E&M", 145.00, 92.00, "Z00.00", "25"),
        ("99214", "Office outpatient visit, established, moderate", "E&M", 215.00, 132.00, "I10", "25"),
        ("99215", "Office outpatient visit, established, high", "E&M", 295.00, 184.00, "E11.9", "25"),
        ("99284", "Emergency dept visit, moderate-high severity", "Emergency", 680.00, 410.00, "R07.9", "25"),
        ("93000", "Electrocardiogram (ECG), complete", "Cardiology", 110.00, 48.00, "I10", "59"),
        ("93306", "Echocardiography, transthoracic, complete", "Cardiology", 850.00, 465.00, "I50.9", "26"),
        ("20610", "Arthrocentesis, major joint or bursa", "Orthopedics", 240.00, 118.00, "M17.11", "59"),
        ("27447", "Total knee arthroplasty", "Surgery", 4200.00, 2150.00, "M17.11", "RT"),
        ("29881", "Knee arthroscopy with meniscectomy", "Surgery", 2650.00, 1340.00, "S83.241A", "LT"),
        ("71046", "Chest X-ray, 2 views", "Radiology", 160.00, 68.00, "J18.9", "26"),
        ("73721", "MRI lower extremity joint without contrast", "Radiology", 1150.00, 540.00, "M25.561", "TC"),
        ("45380", "Colonoscopy with biopsy", "Gastroenterology", 1480.00, 720.00, "K63.5", "59"),
        ("11102", "Tangential biopsy of skin, single lesion", "Dermatology", 210.00, 105.00, "L82.1", "59"),
        ("80053", "Comprehensive metabolic panel", "Lab", 85.00, 24.00, "E78.5", "91"),
        ("36415", "Collection of venous blood by venipuncture", "Lab", 32.00, 9.50, "E78.5", "59"),
        ("90837", "Psychotherapy, 60 minutes", "Behavioral", 195.00, 138.00, "F33.1", "GT"),
    ]
    return pd.DataFrame(
        procedures,
        columns=[
            "cpt_code",
            "cpt_description",
            "service_category",
            "standard_billed_rate",
            "medicare_benchmark_allowed",
            "common_icd10",
            "expected_modifier",
        ],
    )


# ==============================================================================
# 3. DIMENSION: DENIAL CODES - CARC / RARC (dim_denial_codes.csv)
# ==============================================================================
def build_dim_denial_codes() -> pd.DataFrame:
    codes = [
        ("PAID", "N/A", "Paid / Contractual Allowance Only", "Contractual", False, 0.00),
        ("CO-45", "N381", "Charge exceeds fee schedule/maximum allowable", "Contractual", False, 0.04),
        ("CO-97", "M15", "Payment adjusted because benefit is included in another service (NCCI Bundling)", "Coding/Bundling", True, 0.68),
        ("CO-4", "N519", "Procedure code inconsistent with modifier used or required modifier missing", "Coding/Modifier", True, 0.74),
        ("CO-16", "M127", "Claim/service lacks information or has submission/billing error", "Missing Info", True, 0.79),
        ("CO-18", "N522", "Exact duplicate claim/service", "Duplicate", True, 0.31),
        ("CO-29", "N30", "The time limit for filing has expired", "Timely Filing", True, 0.22),
        ("CO-50", "N115", "Non-covered service; not deemed a medical necessity by payer", "Medical Necessity", True, 0.46),
        ("CO-197", "N362", "Precertification/authorization/notification absent", "Authorization", True, 0.52),
        ("CO-22", "N479", "Care may be covered by another payer per Coordination of Benefits", "COB", True, 0.64),
    ]
    return pd.DataFrame(
        codes,
        columns=[
            "carc_code",
            "rarc_code",
            "denial_description",
            "denial_category",
            "is_preventable",
            "base_overturn_probability",
        ],
    )


# ==============================================================================
# 4. FACT TABLE: CLAIM LINES & ADJUDICATION (fact_claims.csv)
# ==============================================================================
def build_fact_claims(
    n_lines: int,
    df_providers: pd.DataFrame,
    df_procedures: pd.DataFrame,
    df_denials: pd.DataFrame,
) -> pd.DataFrame:
    payers = [
        ("Commercial PPO", 0.42, 1.25),
        ("Medicare Advantage", 0.28, 1.00),
        ("Commercial HMO", 0.16, 1.12),
        ("Medicaid Managed Care", 0.14, 0.82),
    ]
    payer_names = [p[0] for p in payers]
    payer_probs = [p[1] for p in payers]
    payer_multipliers = {p[0]: p[2] for p in payers}

    # Map specialty to preferred CPT codes for clinical realism
    spec_to_cpts = {
        "Internal Medicine": ["99213", "99214", "99215", "80053", "36415"],
        "Orthopedic Surgery": ["20610", "27447", "29881", "99214", "73721"],
        "Cardiology": ["93000", "93306", "99214", "99215"],
        "Emergency Medicine": ["99284", "71046", "93000", "80053"],
        "Radiology": ["71046", "73721"],
        "General Surgery": ["27447", "29881", "45380", "99214"],
        "Dermatology": ["11102", "99213", "99214"],
        "Gastroenterology": ["45380", "99214", "80053"],
    }

    proc_lookup = df_procedures.set_index("cpt_code").to_dict("index")
    denial_lookup = df_denials.set_index("carc_code").to_dict("index")
    prov_records = df_providers.to_dict("records")

    total_days = (END_DATE - START_DATE).days
    rows = []

    # Generate multi-line claims (~1.45 lines per claim header)
    claim_counter = 500000
    line_num = 1
    current_prov = prov_records[0]
    current_payer = payer_names[0]
    current_dos = START_DATE
    current_sub_id = hash_id("SUB", 1)
    current_freq = "1"

    for i in range(n_lines):
        # Start a new claim header ~68% of the time
        if i == 0 or np.random.rand() < 0.68:
            claim_counter += 1
            line_num = 1
            current_prov = prov_records[np.random.randint(0, len(prov_records))]
            current_payer = np.random.choice(payer_names, p=payer_probs)
            current_dos = START_DATE + timedelta(days=int(np.random.randint(0, total_days)))
            current_sub_id = hash_id("SUB", np.random.randint(1, 9500))
            # 12% of claims are corrected claims (Frequency Code 7)
            current_freq = "7" if np.random.rand() < 0.12 else "1"
        else:
            line_num += 1

        eligible_cpts = spec_to_cpts[current_prov["specialty"]]
        cpt = np.random.choice(eligible_cpts)
        proc = proc_lookup[cpt]

        # Submission lag: usually 2-25 days, occasional tail > 90 days
        if np.random.rand() < 0.045:
            lag_days = int(np.random.randint(92, 165))
        else:
            lag_days = int(np.random.gamma(shape=2.2, scale=6.5)) + 1

        submission_date = current_dos + timedelta(days=lag_days)
        adjudication_days = int(np.random.randint(4, 22))
        adjudication_date = submission_date + timedelta(days=adjudication_days)

        # Units & Pricing
        units = int(np.random.choice([1, 2, 3], p=[0.88, 0.09, 0.03]))
        rate_jitter = np.random.uniform(0.92, 1.15)
        billed_amount = round(proc["standard_billed_rate"] * units * rate_jitter, 2)

        net_factor = 1.0 if current_prov["network_status"] == "In-Network" else 0.72
        expected_allowed = round(
            proc["medicare_benchmark_allowed"]
            * payer_multipliers[current_payer]
            * net_factor
            * units,
            2,
        )

        # Modifier assignment (sometimes omitted when required -> triggers CO-4/CO-97)
        modifier_omitted = np.random.rand() < (current_prov["coding_risk_score"] * 0.65)
        if modifier_omitted:
            applied_modifier = ""
        else:
            applied_modifier = (
                proc["expected_modifier"]
                if np.random.rand() < 0.72
                else ""
            )

        # Realistic Adjudication & Denial Assignment Logic
        if lag_days > 90 and current_freq == "1":
            carc = "CO-29"  # Timely filing expired
        elif current_freq == "7" and np.random.rand() < 0.14:
            carc = "CO-18"  # Corrected claim misrouted as duplicate
        elif modifier_omitted and cpt in ["99213", "99214", "99215", "93000", "20610", "11102"]:
            carc = np.random.choice(["CO-97", "CO-4"], p=[0.62, 0.38])
        elif billed_amount > 1000 and np.random.rand() < 0.11:
            carc = np.random.choice(["CO-197", "CO-50"], p=[0.55, 0.45])
        elif np.random.rand() < (current_prov["coding_risk_score"] * 0.35):
            carc = np.random.choice(["CO-16", "CO-22"], p=[0.70, 0.30])
        else:
            # Clean adjudication: 78% paid with contractual write-off, 22% paid in full
            carc = "CO-45" if billed_amount > expected_allowed else "PAID"

        denial_info = denial_lookup[carc]
        is_denied = denial_info["is_preventable"]

        if is_denied:
            allowed_amount = 0.00
            paid_amount = 0.00
            contractual_adj = 0.00
            denied_amount = billed_amount
        else:
            allowed_amount = min(billed_amount, expected_allowed)
            # 15% patient copay/coinsurance on allowed amount
            patient_resp = round(allowed_amount * np.random.choice([0.0, 0.10, 0.20], p=[0.45, 0.30, 0.25]), 2)
            paid_amount = round(max(0.00, allowed_amount - patient_resp), 2)
            contractual_adj = round(max(0.00, billed_amount - allowed_amount), 2)
            denied_amount = 0.00

        # Appeal Workflow & Outcomes for Denied Lines
        appeal_status = "Not Applicable"
        appeal_outcome = "Not Applicable"
        recovered_amount = 0.00
        appeal_tat_days = np.nan

        if is_denied:
            # Higher-dollar denials are appealed more aggressively
            appeal_prob = 0.82 if denied_amount >= 250 else 0.48
            if np.random.rand() < appeal_prob:
                appeal_status = "Appealed"
                appeal_tat_days = int(np.random.randint(12, 48))
                overturn_prob = denial_info["base_overturn_probability"]
                # Corrected claims (freq 7) with missing info overturn more often
                if current_freq == "7" and carc in ["CO-16", "CO-18"]:
                    overturn_prob = min(0.92, overturn_prob + 0.18)

                if np.random.rand() < overturn_prob:
                    appeal_outcome = "Overturned - Paid"
                    recovered_amount = round(expected_allowed * 0.90, 2)
                else:
                    appeal_outcome = "Upheld - Denied"
            else:
                appeal_status = "Written Off (Unappealed)"
                appeal_outcome = "No Appeal Filed"

        rows.append(
            {
                "claim_line_id": f"CLM-{claim_counter}-{line_num:02d}",
                "claim_id": f"CLM-{claim_counter}",
                "line_number": line_num,
                "claim_frequency_code": current_freq,
                "subscriber_id": current_sub_id,
                "provider_id": current_prov["provider_id"],
                "payer_plan": current_payer,
                "service_date": current_dos.strftime("%Y-%m-%d"),
                "submission_date": submission_date.strftime("%Y-%m-%d"),
                "adjudication_date": adjudication_date.strftime("%Y-%m-%d"),
                "submission_lag_days": lag_days,
                "adjudication_tat_days": adjudication_days,
                "cpt_code": cpt,
                "modifier": applied_modifier if applied_modifier else None,
                "icd10_primary": proc["common_icd10"],
                "units": units,
                "billed_amount": billed_amount,
                "expected_allowed_amount": expected_allowed,
                "allowed_amount": allowed_amount,
                "contractual_adj_amount": contractual_adj,
                "denied_amount": denied_amount,
                "paid_amount": paid_amount,
                "carc_code": carc,
                "rarc_code": denial_info["rarc_code"],
                "claim_status": "Denied" if is_denied else "Paid",
                "appeal_status": appeal_status,
                "appeal_outcome": appeal_outcome,
                "appeal_tat_days": appeal_tat_days,
                "recovered_amount": recovered_amount,
            }
        )

    return pd.DataFrame(rows)


# ==============================================================================
# MAIN EXECUTION
# ==============================================================================
def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Generating dimension tables...")
    df_providers = build_dim_providers(NUM_PROVIDERS)
    df_procedures = build_dim_procedures()
    df_denials = build_dim_denial_codes()

    print(f"Generating {NUM_CLAIM_LINES:,} synthetic claim lines...")
    df_claims = build_fact_claims(NUM_CLAIM_LINES, df_providers, df_procedures, df_denials)

    # Export CSVs ready for SQL bulk import & Power BI
    df_providers.to_csv(os.path.join(OUTPUT_DIR, "dim_providers.csv"), index=False)
    df_procedures.to_csv(os.path.join(OUTPUT_DIR, "dim_procedures.csv"), index=False)
    df_denials.to_csv(os.path.join(OUTPUT_DIR, "dim_denial_codes.csv"), index=False)
    df_claims.to_csv(os.path.join(OUTPUT_DIR, "fact_claims.csv"), index=False)

    # Quick validation summary for README documentation
    total_billed = df_claims["billed_amount"].sum()
    total_denied = df_claims["denied_amount"].sum()
    total_recovered = df_claims["recovered_amount"].sum()
    denial_rate = (df_claims["claim_status"] == "Denied").mean() * 100

    print("\n--- GENERATION COMPLETE ---")
    print(f"Output directory : ./{OUTPUT_DIR}/")
    print(f"Total Claim Lines: {len(df_claims):,}")
    print(f"Total Billed     : ${total_billed:,.2f}")
    print(f"Preventable Denial Rate: {denial_rate:.2f}%")
    print(f"Total Denied Amt : ${total_denied:,.2f}")
    print(f"Appeal Recovered : ${total_recovered:,.2f}")
    print("\nTop Denial Codes:")
    print(df_claims[df_claims["claim_status"] == "Denied"]["carc_code"].value_counts())


if __name__ == "__main__":
    main()
