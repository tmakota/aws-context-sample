"""
Workforce Management Data Generator

Generates Parquet files for workforce management data:
- shifts (partitioned by year/month)
- time_attendance (partitioned by year/month)
- overtime (partitioned by year/month)
- skills (single file)
- capacity (partitioned by year/quarter)

Reads shared_employees.json and uses consistent employee_ids across all tables.
"""

import json
import os
import random
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from config import DEPARTMENTS, LOCATIONS

# Build department_id -> department_name lookup
DEPT_ID_TO_NAME = {d["id"]: d["name"] for d in DEPARTMENTS}

# Reproducible randomness
RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Reference data
# ---------------------------------------------------------------------------

SHIFT_WEIGHTS_BY_DEPARTMENT = {
    "Engineering": {"day": 0.80, "swing": 0.15, "night": 0.05},
    "Product Management": {"day": 0.90, "swing": 0.08, "night": 0.02},
    "Data Science": {"day": 0.75, "swing": 0.18, "night": 0.07},
    "Sales": {"day": 0.85, "swing": 0.12, "night": 0.03},
    "Marketing": {"day": 0.90, "swing": 0.08, "night": 0.02},
    "Customer Success": {"day": 0.60, "swing": 0.25, "night": 0.15},
    "Finance": {"day": 0.90, "swing": 0.08, "night": 0.02},
    "Human Resources": {"day": 0.90, "swing": 0.08, "night": 0.02},
    "Legal": {"day": 0.92, "swing": 0.06, "night": 0.02},
    "Operations": {"day": 0.55, "swing": 0.30, "night": 0.15},
    "IT Infrastructure": {"day": 0.50, "swing": 0.30, "night": 0.20},
    "Executive": {"day": 0.95, "swing": 0.04, "night": 0.01},
}

# Default weights if department is not in the mapping
DEFAULT_SHIFT_WEIGHTS = {"day": 0.70, "swing": 0.20, "night": 0.10}

SHIFT_TIMES = {
    "day": (time(9, 0), time(17, 0)),
    "swing": (time(15, 0), time(23, 0)),
    "night": (time(23, 0), time(7, 0)),  # crosses midnight
}

ATTENDANCE_STATUS_WEIGHTS = {
    "present": 0.85,
    "late": 0.08,
    "early_departure": 0.04,
    "absent": 0.03,
}

OVERTIME_REASONS = {
    "project_deadline": 0.40,
    "coverage": 0.25,
    "client_request": 0.20,
    "emergency": 0.15,
}

SKILLS_POOL = [
    "Python", "Java", "SQL", "Excel", "Project Management",
    "Data Analysis", "Cloud Computing", "Machine Learning",
    "Leadership", "Communication", "Agile", "DevOps",
    "Financial Analysis", "Salesforce", "JavaScript", "React",
    "Kubernetes", "Terraform", "Tableau", "Power BI",
    "Statistical Modeling", "Public Speaking", "Negotiation",
    "Risk Management", "Compliance", "Technical Writing",
]

SKILLS_BY_DEPARTMENT = {
    "Engineering": ["Python", "Java", "JavaScript", "React", "SQL", "DevOps", "Kubernetes", "Terraform", "Agile", "Cloud Computing"],
    "Product Management": ["Project Management", "Agile", "SQL", "Data Analysis", "Communication", "Leadership", "Excel", "Tableau"],
    "Data Science": ["Python", "SQL", "Machine Learning", "Statistical Modeling", "Data Analysis", "Tableau", "Power BI", "Cloud Computing"],
    "Sales": ["Salesforce", "Communication", "Negotiation", "Excel", "Public Speaking", "Leadership"],
    "Marketing": ["Data Analysis", "Excel", "Communication", "Public Speaking", "Tableau", "SQL", "Salesforce"],
    "Customer Success": ["Salesforce", "Communication", "Excel", "Data Analysis", "Project Management", "Leadership"],
    "Finance": ["Financial Analysis", "Excel", "SQL", "Risk Management", "Compliance", "Power BI"],
    "Human Resources": ["Communication", "Leadership", "Excel", "Compliance", "Project Management", "Data Analysis"],
    "Legal": ["Compliance", "Risk Management", "Communication", "Technical Writing", "Negotiation", "Leadership"],
    "Operations": ["Project Management", "Excel", "Data Analysis", "Agile", "Leadership", "Communication", "DevOps"],
    "IT Infrastructure": ["Cloud Computing", "DevOps", "Kubernetes", "Terraform", "Python", "SQL", "Agile"],
    "Executive": ["Leadership", "Communication", "Public Speaking", "Negotiation", "Project Management", "Financial Analysis"],
}

PROFICIENCY_LEVELS = ["Beginner", "Intermediate", "Advanced", "Expert"]

CERTIFICATIONS_BY_DEPARTMENT = {
    "Engineering": ["AWS Certified Solutions Architect", "AWS Certified Developer", "Certified Kubernetes Administrator", "Google Cloud Professional"],
    "Product Management": ["PMP", "Certified Scrum Master", "SAFe Agilist"],
    "Data Science": ["AWS Certified Machine Learning", "Google Cloud Professional Data Engineer", "Databricks Certified Associate"],
    "Sales": ["Salesforce Certified Administrator", "HubSpot Inbound Certification"],
    "Marketing": ["Google Analytics Certified", "HubSpot Inbound Certification", "Meta Certified Digital Marketing Associate"],
    "Customer Success": ["Salesforce Certified Administrator", "ITIL Foundation"],
    "Finance": ["CPA", "CFA Level I", "CFA Level II", "Six Sigma Green Belt"],
    "Human Resources": ["PHR", "SPHR", "SHRM-CP"],
    "Legal": ["Certified Compliance & Ethics Professional", "CIPP/US"],
    "Operations": ["Six Sigma Green Belt", "Six Sigma Black Belt", "PMP", "ITIL Foundation"],
    "IT Infrastructure": ["AWS Certified Solutions Architect", "CISSP", "CompTIA Security+", "Certified Kubernetes Administrator"],
    "Executive": ["PMP", "Six Sigma Black Belt", "CFA Level III"],
}

HEADCOUNT_TARGETS = {
    "Engineering": 110,
    "Product Management": 45,
    "Data Science": 60,
    "Sales": 120,
    "Marketing": 70,
    "Customer Success": 80,
    "Finance": 50,
    "Human Resources": 40,
    "Legal": 25,
    "Operations": 90,
    "IT Infrastructure": 55,
    "Executive": 15,
}


# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def _weighted_choice(rng: random.Random, options: dict) -> str:
    """Pick a key from {option: weight} dict using the given RNG."""
    keys = list(options.keys())
    weights = list(options.values())
    return rng.choices(keys, weights=weights, k=1)[0]


def _business_days_in_year(year: int) -> list[date]:
    """Return a list of weekday dates for the given year."""
    days = []
    d = date(year, 1, 1)
    end = date(year, 12, 31)
    while d <= end:
        if d.weekday() < 5:  # Mon-Fri
            days.append(d)
        d += timedelta(days=1)
    return days


def _write_partitioned_parquet(df: pd.DataFrame, base_dir: str, partition_cols: list[str]):
    """Write a DataFrame to partitioned Parquet files."""
    if df.empty:
        return

    for keys, group in df.groupby(partition_cols):
        if isinstance(keys, (str, int)):
            keys = (keys,)

        # Build partition path
        parts = []
        for col, val in zip(partition_cols, keys):
            parts.append(f"{col}={val}")
        part_dir = os.path.join(base_dir, *parts)
        os.makedirs(part_dir, exist_ok=True)

        # Drop partition columns from the data (they are in the directory path)
        write_df = group.drop(columns=partition_cols)
        table = pa.Table.from_pandas(write_df, preserve_index=False)
        pq.write_table(table, os.path.join(part_dir, "data.parquet"))


# ---------------------------------------------------------------------------
# Generator functions
# ---------------------------------------------------------------------------

def _generate_shifts(rng: random.Random, employees: list[dict], workdays: list[date]) -> pd.DataFrame:
    """Generate shift records for active employees across workdays."""
    records = []
    for emp in employees:
        if emp.get("employment_status", "active") not in ("active", "on_leave"):
            continue

        dept = DEPT_ID_TO_NAME.get(emp.get("department_id", 1), "Engineering")
        location = emp.get("location", "New York, NY")
        shift_weights = SHIFT_WEIGHTS_BY_DEPARTMENT.get(dept, DEFAULT_SHIFT_WEIGHTS)

        for d in workdays:
            shift_type = _weighted_choice(rng, shift_weights)
            start_time, end_time = SHIFT_TIMES[shift_type]
            scheduled_start = datetime.combine(d, start_time)

            if shift_type == "night":
                # Night shift ends the next morning
                scheduled_end = datetime.combine(d + timedelta(days=1), end_time)
            else:
                scheduled_end = datetime.combine(d, end_time)

            records.append({
                "employee_id": emp["employee_id"],
                "shift_date": d.isoformat(),
                "shift_type": shift_type,
                "scheduled_start": scheduled_start.isoformat(),
                "scheduled_end": scheduled_end.isoformat(),
                "department": dept,
                "location": location,
                "year": str(d.year),
                "month": f"{d.month:02d}",
            })

    return pd.DataFrame(records)


def _generate_time_attendance(
    rng: random.Random,
    employees: list[dict],
    workdays: list[date],
    shifts_df: pd.DataFrame,
) -> pd.DataFrame:
    """Generate time and attendance records correlated with shifts."""
    # Build a lookup: (employee_id, shift_date) -> shift record
    shift_lookup = {}
    for _, row in shifts_df.iterrows():
        shift_lookup[(row["employee_id"], row["shift_date"])] = row

    records = []
    for emp in employees:
        if emp.get("employment_status", "active") not in ("active", "on_leave"):
            continue

        for d in workdays:
            key = (emp["employee_id"], d.isoformat())
            shift = shift_lookup.get(key)
            if shift is None:
                continue

            status = _weighted_choice(rng, ATTENDANCE_STATUS_WEIGHTS)

            if status == "absent":
                records.append({
                    "employee_id": emp["employee_id"],
                    "work_date": d.isoformat(),
                    "clock_in": None,
                    "clock_out": None,
                    "actual_hours": 0.0,
                    "break_minutes": 0,
                    "status": "absent",
                    "year": str(d.year),
                    "month": f"{d.month:02d}",
                })
                continue

            # Parse scheduled times
            sched_start = datetime.fromisoformat(shift["scheduled_start"])
            sched_end = datetime.fromisoformat(shift["scheduled_end"])

            # Clock-in variation: +/- 15 minutes
            clock_in_offset = rng.randint(-15, 15)
            clock_in = sched_start + timedelta(minutes=clock_in_offset)

            if status == "late":
                # Late arrivals: 5-45 min late
                clock_in = sched_start + timedelta(minutes=rng.randint(5, 45))
            elif status == "early_departure":
                # Normal arrival
                clock_in = sched_start + timedelta(minutes=rng.randint(-10, 5))

            # Clock-out variation: +/- 30 minutes
            clock_out_offset = rng.randint(-30, 30)
            clock_out = sched_end + timedelta(minutes=clock_out_offset)

            if status == "early_departure":
                # Leave 30-120 min early
                clock_out = sched_end - timedelta(minutes=rng.randint(30, 120))

            # Calculate actual hours
            delta = (clock_out - clock_in).total_seconds() / 3600.0
            break_minutes = rng.choice([30, 60])
            actual_hours = round(max(0, delta - break_minutes / 60.0), 2)

            records.append({
                "employee_id": emp["employee_id"],
                "work_date": d.isoformat(),
                "clock_in": clock_in.isoformat(),
                "clock_out": clock_out.isoformat(),
                "actual_hours": actual_hours,
                "break_minutes": break_minutes,
                "status": status,
                "year": str(d.year),
                "month": f"{d.month:02d}",
            })

    return pd.DataFrame(records)


def _generate_overtime(
    rng: random.Random,
    employees: list[dict],
    attendance_df: pd.DataFrame,
) -> pd.DataFrame:
    """Generate overtime records from ~2% of attendance records to yield ~5K total."""
    # Build manager lookup for approved_by
    managers = [e["employee_id"] for e in employees if e.get("job_level", 1) >= 4]
    if not managers:
        managers = [employees[0]["employee_id"]]

    # Department to manager mapping (use department name for consistency)
    dept_managers = {}
    for emp in employees:
        dept = DEPT_ID_TO_NAME.get(emp.get("department_id", 1), "Engineering")
        if emp.get("job_level", 1) >= 4 and dept not in dept_managers:
            dept_managers[dept] = emp["employee_id"]

    # Filter for non-absent records
    eligible = attendance_df[attendance_df["status"] != "absent"].copy()
    # Sample ~2% to get approximately 5K records
    sample_size = min(int(len(eligible) * 0.02), len(eligible))
    overtime_indices = rng.sample(range(len(eligible)), sample_size)
    overtime_rows = eligible.iloc[overtime_indices]

    records = []
    for _, row in overtime_rows.iterrows():
        work_date = date.fromisoformat(row["work_date"])
        is_weekend_adjacent = work_date.weekday() in (0, 4)  # Mon or Fri (weekend-adjacent for context)

        overtime_hours = round(rng.uniform(1.0, 4.0), 2)
        # Double-time for overtime > 2 hours or on weekend-adjacent days with high hours
        double_time_hours = 0.0
        if overtime_hours > 2.0:
            double_time_hours = round(overtime_hours - 2.0, 2)

        reason = _weighted_choice(rng, OVERTIME_REASONS)

        # Find the department manager, or pick a random manager
        emp_id = row["employee_id"]
        emp_dept = None
        for emp in employees:
            if emp["employee_id"] == emp_id:
                emp_dept = DEPT_ID_TO_NAME.get(emp.get("department_id", 1), "Engineering")
                break

        approved_by = dept_managers.get(emp_dept, rng.choice(managers))
        # Don't approve your own overtime
        if approved_by == emp_id:
            approved_by = rng.choice([m for m in managers if m != emp_id] or managers)

        records.append({
            "employee_id": emp_id,
            "work_date": row["work_date"],
            "regular_hours": row.get("actual_hours", 8.0),
            "overtime_hours": overtime_hours,
            "double_time_hours": double_time_hours,
            "reason": reason,
            "approved_by": approved_by,
            "year": row["year"],
            "month": row["month"],
        })

    return pd.DataFrame(records)


def _generate_skills(rng: random.Random, employees: list[dict]) -> pd.DataFrame:
    """Generate skills and certifications for each employee."""
    records = []

    for emp in employees:
        dept = DEPT_ID_TO_NAME.get(emp.get("department_id", 1), "Engineering")
        emp_id = emp["employee_id"]

        # Skills: 2-5 per employee
        dept_skills = SKILLS_BY_DEPARTMENT.get(dept, SKILLS_POOL[:8])
        num_skills = rng.randint(2, 5)
        chosen_skills = rng.sample(dept_skills, min(num_skills, len(dept_skills)))

        # Add some cross-department skills occasionally
        if rng.random() < 0.3 and num_skills > len(chosen_skills):
            extra = rng.choice([s for s in SKILLS_POOL if s not in chosen_skills])
            chosen_skills.append(extra)

        for skill in chosen_skills:
            # Higher job level -> higher proficiency tendency
            job_level = emp.get("job_level", 2)
            if job_level >= 5:
                prof_weights = [0.02, 0.10, 0.38, 0.50]
            elif job_level >= 3:
                prof_weights = [0.05, 0.25, 0.45, 0.25]
            else:
                prof_weights = [0.20, 0.45, 0.25, 0.10]

            proficiency = rng.choices(PROFICIENCY_LEVELS, weights=prof_weights, k=1)[0]

            records.append({
                "employee_id": emp_id,
                "skill_name": skill,
                "proficiency_level": proficiency,
                "certification_name": None,
                "certified_date": None,
                "expiry_date": None,
            })

        # Certifications: 0-3 per employee
        dept_certs = CERTIFICATIONS_BY_DEPARTMENT.get(dept, [])
        num_certs = rng.randint(0, min(3, len(dept_certs)))
        chosen_certs = rng.sample(dept_certs, num_certs) if num_certs > 0 else []

        for cert in chosen_certs:
            # Certified within the last 1-5 years
            days_ago = rng.randint(60, 1825)
            certified_date = date(2026, 12, 13) - timedelta(days=days_ago)

            # Expiry: 2-3 years after certification, some already expired
            expiry_offset = rng.randint(730, 1095)
            expiry_date = certified_date + timedelta(days=expiry_offset)

            records.append({
                "employee_id": emp_id,
                "skill_name": None,
                "proficiency_level": None,
                "certification_name": cert,
                "certified_date": certified_date.isoformat(),
                "expiry_date": expiry_date.isoformat(),
            })

    return pd.DataFrame(records)


def _generate_capacity(rng: random.Random, employees: list[dict]) -> pd.DataFrame:
    """Generate capacity planning data per department per quarter for 2025-2026."""
    records = []

    # Count actual headcount per department (all statuses)
    dept_counts = {}
    active_counts = {}
    for emp in employees:
        dept = DEPT_ID_TO_NAME.get(emp.get("department_id", 1), "Engineering")
        dept_counts[dept] = dept_counts.get(dept, 0) + 1
        if emp.get("employment_status", "active") == "active":
            active_counts[dept] = active_counts.get(dept, 0) + 1

    for year in [2025, 2026]:
        for quarter in range(1, 5):
            for dept_info in DEPARTMENTS:
                dept_name = dept_info["name"]
                target = HEADCOUNT_TARGETS.get(dept_name, 50)
                base_actual = active_counts.get(dept_name, 0)

                # Add quarterly variation
                variation = rng.randint(-5, 5)
                headcount_actual = max(1, base_actual + variation)

                # FTE calculations (some part-time, on-leave reduce FTE)
                fte_actual = round(headcount_actual * rng.uniform(0.88, 0.98), 1)
                fte_target = round(target * 0.95, 1)

                open_positions = max(0, target - headcount_actual + rng.randint(0, 3))
                attrition_rate = round(rng.uniform(0.02, 0.18), 4)

                # Attrition tends to be higher for earlier quarters and certain departments
                if dept_name in ("Sales", "Customer Success"):
                    attrition_rate = round(rng.uniform(0.08, 0.22), 4)
                elif dept_name in ("Executive", "Legal"):
                    attrition_rate = round(rng.uniform(0.01, 0.08), 4)

                records.append({
                    "department": dept_name,
                    "headcount_actual": headcount_actual,
                    "headcount_target": target,
                    "fte_actual": fte_actual,
                    "fte_target": fte_target,
                    "open_positions": open_positions,
                    "attrition_rate": attrition_rate,
                    "year": str(year),
                    "quarter": str(quarter),
                })

    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# Public entry point
# ---------------------------------------------------------------------------

def generate_workforce(employees: list[dict]) -> None:
    """
    Generate all workforce management Parquet files.

    Args:
        employees: List of employee dicts from shared_employees.json.
                   Each dict must have at minimum: employee_id, department,
                   location, status, job_level.
    """
    rng = random.Random(RANDOM_SEED)
    base_dir = os.path.join(os.path.dirname(__file__), "..", "seed", "workforce")
    base_dir = os.path.abspath(base_dir)

    print(f"Generating workforce data in {base_dir}")
    print(f"  Employees loaded: {len(employees)}")

    active_employees = [e for e in employees if e.get("employment_status", "active") in ("active", "on_leave")]
    print(f"  Active/on-leave employees: {len(active_employees)}")

    # Workdays for 2026
    workdays_2026 = _business_days_in_year(2026)
    # Limit to ~250 workdays (full year has ~261)
    workdays = workdays_2026[:250]
    print(f"  Workdays: {len(workdays)}")

    # --- Shifts ---
    print("  Generating shifts...")
    shifts_df = _generate_shifts(rng, employees, workdays)
    shifts_dir = os.path.join(base_dir, "shifts")
    _write_partitioned_parquet(shifts_df, shifts_dir, ["year", "month"])
    print(f"    Shifts: {len(shifts_df)} records")

    # --- Time & Attendance ---
    print("  Generating time & attendance...")
    attendance_df = _generate_time_attendance(rng, employees, workdays, shifts_df)
    attendance_dir = os.path.join(base_dir, "time_attendance")
    _write_partitioned_parquet(attendance_df, attendance_dir, ["year", "month"])
    print(f"    Time & attendance: {len(attendance_df)} records")

    # --- Overtime ---
    print("  Generating overtime...")
    overtime_df = _generate_overtime(rng, employees, attendance_df)
    overtime_dir = os.path.join(base_dir, "overtime")
    _write_partitioned_parquet(overtime_df, overtime_dir, ["year", "month"])
    print(f"    Overtime: {len(overtime_df)} records")

    # --- Skills & Certifications ---
    print("  Generating skills & certifications...")
    skills_df = _generate_skills(rng, employees)
    skills_dir = os.path.join(base_dir, "skills")
    os.makedirs(skills_dir, exist_ok=True)
    table = pa.Table.from_pandas(skills_df, preserve_index=False)
    pq.write_table(table, os.path.join(skills_dir, "data.parquet"))
    print(f"    Skills & certifications: {len(skills_df)} records")

    # --- Capacity Planning ---
    print("  Generating capacity planning...")
    capacity_df = _generate_capacity(rng, employees)
    capacity_dir = os.path.join(base_dir, "capacity")
    _write_partitioned_parquet(capacity_df, capacity_dir, ["year", "quarter"])
    print(f"    Capacity planning: {len(capacity_df)} records")

    print("Workforce data generation complete.")


if __name__ == "__main__":
    seed_dir = os.path.join(os.path.dirname(__file__), "..", "seed")
    employees_file = os.path.join(seed_dir, "shared_employees.json")

    if not os.path.exists(employees_file):
        print(f"Error: {employees_file} not found. Run the employee generator first.")
        raise SystemExit(1)

    with open(employees_file, "r") as f:
        employees = json.load(f)

    generate_workforce(employees)
