"""
Orchestrator for all data generators.
Generates shared employees first, then passes them to each system generator.
"""

from shared_employees import generate_employees
from payroll_generator import generate_payroll
from hr_generator import generate_hr
from workforce_generator import generate_workforce

if __name__ == "__main__":
    print("=" * 60)
    print("Data Generation Pipeline")
    print("=" * 60)

    print("\n[1/4] Generating shared employee data...")
    employees = generate_employees()
    print(f"  Generated {len(employees)} employees")

    statuses = {}
    for e in employees:
        statuses[e["employment_status"]] = statuses.get(e["employment_status"], 0) + 1
    print(f"  Status breakdown: {statuses}")

    print("\n[2/4] Generating payroll data...")
    generate_payroll(employees)

    print("\n[3/4] Generating HR data...")
    generate_hr(employees)

    print("\n[4/4] Generating workforce data...")
    generate_workforce(employees)

    print("\n" + "=" * 60)
    print("Done! Check ../seed/ for output files.")
    print("=" * 60)
