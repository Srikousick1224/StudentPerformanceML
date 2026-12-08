import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


@pytest.fixture
def typical_student():
    return {
        "gender": "Female", "age": 19, "residence": "Urban", "parental_education": "Graduate",
        "family_income": "Medium", "internet_access": "Yes", "previous_gpa": 7.0, "past_failures": 0,
        "attendance_pct": 80.0, "internal_marks": 28.0, "assignments_completed_pct": 80.0,
        "study_hours_per_week": 12.0, "sleep_hours": 7.0, "extracurricular": "Yes",
        "part_time_job": "No", "tutoring": "No", "travel_time_min": 30.0,
    }


@pytest.fixture
def weak_student(typical_student):
    s = dict(typical_student)
    s.update(previous_gpa=4.5, internal_marks=12.0, attendance_pct=50.0, assignments_completed_pct=40.0,
             study_hours_per_week=4.0, past_failures=2, sleep_hours=5.0, part_time_job="Yes")
    return s


@pytest.fixture
def strong_student(typical_student):
    s = dict(typical_student)
    s.update(previous_gpa=9.3, internal_marks=37.0, attendance_pct=96.0, assignments_completed_pct=98.0,
             study_hours_per_week=22.0, tutoring="Yes")
    return s
