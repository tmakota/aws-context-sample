"""
Shared employee data generator.
Produces 1000 employees with consistent IDs used by all downstream generators.
"""

import json
import os
import random
from datetime import date, timedelta

from faker import Faker

from config import (
    ACTIVE_RATIO,
    DEPARTMENTS,
    EMPLOYEE_COUNT,
    JOB_LEVELS,
    LOCATIONS,
    ON_LEAVE_RATIO,
    SEED_DATA_DIR,
    TERMINATED_RATIO,
)

fake = Faker()
Faker.seed(42)
random.seed(42)

# Department weights (must sum to 1.0)
DEPARTMENT_WEIGHTS = {
    1: 0.20,   # Engineering — largest
    2: 0.08,   # Product Management
    3: 0.08,   # Data Science
    4: 0.12,   # Sales
    5: 0.08,   # Marketing
    6: 0.08,   # Customer Success
    7: 0.06,   # Finance
    8: 0.05,   # Human Resources
    9: 0.04,   # Legal
    10: 0.07,  # Operations
    11: 0.07,  # IT Infrastructure
    12: 0.02,  # Executive — smallest (VPs/C-suite only, so few people but high level)
}
# Normalize just in case
_total = sum(DEPARTMENT_WEIGHTS.values())
DEPARTMENT_WEIGHTS = {k: v / _total for k, v in DEPARTMENT_WEIGHTS.items()}

# Job level weights: more junior than senior
JOB_LEVEL_WEIGHTS = {1: 0.15, 2: 0.25, 3: 0.30, 4: 0.15, 5: 0.10, 6: 0.05}

# Department-specific role names
DEPARTMENT_ROLES = {
    1: "Software Engineer",
    2: "Product Manager",
    3: "Data Scientist",
    4: "Sales Representative",
    5: "Marketing Manager",
    6: "Customer Success Manager",
    7: "Financial Analyst",
    8: "HR Specialist",
    9: "Legal Counsel",
    10: "Operations Analyst",
    11: "Systems Engineer",
    12: "Executive Officer",
}


def _weighted_choice(choices_weights: dict):
    """Pick a key from {key: weight} dict."""
    keys = list(choices_weights.keys())
    weights = list(choices_weights.values())
    return random.choices(keys, weights=weights, k=1)[0]


def _generate_hire_date() -> date:
    """Generate a hire date spread over 2016-2026, weighted toward recent years."""
    # Weight recent years more heavily
    year_weights = {
        2016: 0.03,
        2017: 0.04,
        2018: 0.05,
        2019: 0.06,
        2020: 0.08,
        2021: 0.10,
        2022: 0.13,
        2023: 0.15,
        2024: 0.16,
        2025: 0.12,
        2026: 0.08,
    }
    year = _weighted_choice(year_weights)
    month = random.randint(1, 12)
    # Clamp to avoid future dates past mid-2026
    if year == 2026 and month > 10:
        month = random.randint(1, 10)
    day = random.randint(1, 28)  # safe day range
    return date(year, month, day)


def _generate_termination_date(hire_date: date) -> date:
    """Generate a termination date at least 90 days after hire, before today."""
    earliest = hire_date + timedelta(days=90)
    latest = date(2026, 11, 30)
    if earliest >= latest:
        earliest = hire_date + timedelta(days=30)
    if earliest >= latest:
        return latest
    days_range = (latest - earliest).days
    return earliest + timedelta(days=random.randint(0, days_range))


def generate_employees() -> list[dict]:
    """Generate EMPLOYEE_COUNT employees and save to shared JSON file."""
    employees = []
    seen_emails = set()

    # Pre-calculate status assignments
    statuses = (
        ["active"] * int(EMPLOYEE_COUNT * ACTIVE_RATIO)
        + ["terminated"] * int(EMPLOYEE_COUNT * TERMINATED_RATIO)
        + ["on_leave"] * int(EMPLOYEE_COUNT * ON_LEAVE_RATIO)
    )
    # Pad to exactly EMPLOYEE_COUNT
    while len(statuses) < EMPLOYEE_COUNT:
        statuses.append("active")
    random.shuffle(statuses)

    for i in range(EMPLOYEE_COUNT):
        emp_id = f"EMP-{i + 1:04d}"
        first_name = fake.first_name()
        last_name = fake.last_name()

        # Ensure unique email
        base_email = f"{first_name.lower()}.{last_name.lower()}@company.com"
        email = base_email
        counter = 1
        while email in seen_emails:
            email = f"{first_name.lower()}.{last_name.lower()}{counter}@company.com"
            counter += 1
        seen_emails.add(email)

        dob = fake.date_of_birth(minimum_age=25, maximum_age=65)
        hire_date = _generate_hire_date()
        dept_id = _weighted_choice(DEPARTMENT_WEIGHTS)
        job_level = _weighted_choice(JOB_LEVEL_WEIGHTS)

        # Executive dept forces higher levels
        if dept_id == 12:
            job_level = random.choice([5, 6])

        level_info = JOB_LEVELS[job_level]
        role_name = DEPARTMENT_ROLES[dept_id]
        job_title = f"{level_info['title_prefix']} {role_name}"

        salary_min, salary_max = level_info["salary_range"]
        salary = round(random.uniform(salary_min, salary_max) / 1000) * 1000

        status = statuses[i]
        termination_date = None
        if status == "terminated":
            termination_date = _generate_termination_date(hire_date).isoformat()

        location = random.choice(LOCATIONS)
        ssn = fake.ssn()

        emp = {
            "employee_id": emp_id,
            "ssn": ssn,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "date_of_birth": dob.isoformat(),
            "hire_date": hire_date.isoformat(),
            "department_id": dept_id,
            "job_title": job_title,
            "job_level": job_level,
            "manager_employee_id": None,  # assigned in second pass
            "salary": salary,
            "employment_status": status,
            "termination_date": termination_date,
            "location": location,
        }
        employees.append(emp)

    # --- Build manager hierarchy ---
    # Group employees by department and level
    dept_level_map: dict[int, dict[int, list[str]]] = {}
    for emp in employees:
        dept = emp["department_id"]
        level = emp["job_level"]
        dept_level_map.setdefault(dept, {}).setdefault(level, []).append(emp["employee_id"])

    emp_lookup = {e["employee_id"]: e for e in employees}

    for emp in employees:
        dept = emp["department_id"]
        level = emp["job_level"]

        if level == 6:
            # VP/C-suite — no manager
            emp["manager_employee_id"] = None
            continue

        # Find someone at the next level up in the same department
        target_level = level + 1
        manager_id = None

        while target_level <= 6:
            candidates = dept_level_map.get(dept, {}).get(target_level, [])
            if candidates:
                manager_id = random.choice(candidates)
                break
            target_level += 1

        # If no manager found in dept, find any level 6 employee
        if manager_id is None:
            all_level6 = []
            for d, levels in dept_level_map.items():
                all_level6.extend(levels.get(6, []))
            if all_level6:
                manager_id = random.choice(all_level6)

        emp["manager_employee_id"] = manager_id

    # --- Save to JSON ---
    output_dir = os.path.join(os.path.dirname(__file__), SEED_DATA_DIR)
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "shared_employees.json")

    with open(output_path, "w") as f:
        json.dump(employees, f, indent=2)

    print(f"  Saved {len(employees)} employees to {output_path}")
    return employees


if __name__ == "__main__":
    emps = generate_employees()
    # Quick stats
    statuses = {}
    for e in emps:
        statuses[e["employment_status"]] = statuses.get(e["employment_status"], 0) + 1
    print(f"  Status breakdown: {statuses}")
    depts = {}
    for e in emps:
        d = e["department_id"]
        depts[d] = depts.get(d, 0) + 1
    print(f"  Department sizes: {dict(sorted(depts.items()))}")
    levels = {}
    for e in emps:
        lv = e["job_level"]
        levels[lv] = levels.get(lv, 0) + 1
    print(f"  Level distribution: {dict(sorted(levels.items()))}")
