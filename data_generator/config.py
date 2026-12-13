EMPLOYEE_COUNT = 1000
ACTIVE_RATIO = 0.85  # 850 active
TERMINATED_RATIO = 0.12  # 120 terminated
ON_LEAVE_RATIO = 0.03  # 30 on leave

DEPARTMENTS = [
    {"id": 1, "name": "Engineering", "division": "Technology", "cost_center": "CC-1001"},
    {"id": 2, "name": "Product Management", "division": "Technology", "cost_center": "CC-1002"},
    {"id": 3, "name": "Data Science", "division": "Technology", "cost_center": "CC-1003"},
    {"id": 4, "name": "Sales", "division": "Revenue", "cost_center": "CC-2001"},
    {"id": 5, "name": "Marketing", "division": "Revenue", "cost_center": "CC-2002"},
    {"id": 6, "name": "Customer Success", "division": "Revenue", "cost_center": "CC-2003"},
    {"id": 7, "name": "Finance", "division": "Operations", "cost_center": "CC-3001"},
    {"id": 8, "name": "Human Resources", "division": "Operations", "cost_center": "CC-3002"},
    {"id": 9, "name": "Legal", "division": "Operations", "cost_center": "CC-3003"},
    {"id": 10, "name": "Operations", "division": "Operations", "cost_center": "CC-3004"},
    {"id": 11, "name": "IT Infrastructure", "division": "Technology", "cost_center": "CC-1004"},
    {"id": 12, "name": "Executive", "division": "Executive", "cost_center": "CC-4001"},
]

JOB_LEVELS = {
    1: {"title_prefix": "Junior", "salary_range": (45000, 65000)},
    2: {"title_prefix": "Associate", "salary_range": (60000, 85000)},
    3: {"title_prefix": "Senior", "salary_range": (80000, 120000)},
    4: {"title_prefix": "Lead", "salary_range": (110000, 150000)},
    5: {"title_prefix": "Director", "salary_range": (140000, 200000)},
    6: {"title_prefix": "VP", "salary_range": (180000, 300000)},
}

LOCATIONS = [
    "New York, NY",
    "San Francisco, CA",
    "Chicago, IL",
    "Austin, TX",
    "Seattle, WA",
    "Boston, MA",
    "Denver, CO",
    "Atlanta, GA",
]

SEED_DATA_DIR = "../seed"
DATA_START_DATE = "2022-01-01"
DATA_END_DATE = "2026-12-13"
PAY_PERIODS_COUNT = 24  # biweekly, ~1 year
