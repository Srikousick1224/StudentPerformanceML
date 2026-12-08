"""
Generate a realistic synthetic student dataset.

Replace data/students.csv with your own college data (same column names) at any time;
the rest of the pipeline will work unchanged.
"""
from pathlib import Path

import numpy as np
import pandas as pd

RNG = np.random.default_rng(42)
N = 2000
OUT = Path(__file__).resolve().parent / "students.csv"


def generate(n: int = N) -> pd.DataFrame:
    gender = RNG.choice(["Male", "Female"], n)
    age = RNG.integers(17, 24, n)
    residence = RNG.choice(["Urban", "Rural"], n, p=[0.6, 0.4])
    parental_education = RNG.choice(
        ["None", "School", "Graduate", "Postgraduate"], n, p=[0.1, 0.4, 0.35, 0.15]
    )
    family_income = RNG.choice(["Low", "Medium", "High"], n, p=[0.35, 0.45, 0.2])
    internet_access = np.where(
        (residence == "Urban") | (RNG.random(n) < 0.6), "Yes", "No"
    )
    tutoring = RNG.choice(["Yes", "No"], n, p=[0.3, 0.7])
    extracurricular = RNG.choice(["Yes", "No"], n, p=[0.45, 0.55])
    part_time_job = RNG.choice(["Yes", "No"], n, p=[0.2, 0.8])

    previous_gpa = np.clip(RNG.normal(7.0, 1.3, n), 3.0, 10.0).round(2)
    study_hours = np.clip(RNG.gamma(4, 3, n) + (previous_gpa - 7) * 1.5, 0, 45).round(1)
    attendance = np.clip(
        RNG.normal(78, 12, n) + (previous_gpa - 7) * 3 - (part_time_job == "Yes") * 6, 30, 100
    ).round(1)
    assignments = np.clip(
        RNG.normal(75, 15, n) + (study_hours - 12) * 0.8, 10, 100
    ).round(1)
    sleep_hours = np.clip(RNG.normal(7, 1.1, n), 3.5, 10).round(1)
    travel_time = np.clip(
        RNG.normal(30, 15, n) + (residence == "Rural") * 20, 5, 120
    ).round(0)
    past_failures = RNG.choice([0, 1, 2, 3], n, p=[0.72, 0.17, 0.08, 0.03])
    past_failures = np.where(previous_gpa < 5.5, np.maximum(past_failures, 1), past_failures)

    internal_marks = np.clip(
        8 + previous_gpa * 2.2 + attendance * 0.08 + study_hours * 0.15 + RNG.normal(0, 3, n),
        0, 40,
    ).round(1)

    edu_map = {"None": -2.5, "School": 0, "Graduate": 1.5, "Postgraduate": 2.5}
    inc_map = {"Low": -1.5, "Medium": 0, "High": 1.0}

    score = (
        -3
        + previous_gpa * 3.2
        + internal_marks * 0.65
        + attendance * 0.18
        + np.sqrt(study_hours) * 2.8
        + assignments * 0.07
        - past_failures * 3.5
        - np.abs(sleep_hours - 7.5) * 1.3
        - travel_time * 0.03
        + np.vectorize(edu_map.get)(parental_education)
        + np.vectorize(inc_map.get)(family_income)
        + (internet_access == "Yes") * 1.5
        + (tutoring == "Yes") * 2.0
        + (extracurricular == "Yes") * 0.8
        - (part_time_job == "Yes") * 2.5
        + RNG.normal(0, 4, n)
    )
    final_score = np.clip(score, 0, 100).round(1)

    df = pd.DataFrame(
        {
            "student_id": [f"S{1000 + i}" for i in range(n)],
            "gender": gender,
            "age": age,
            "residence": residence,
            "parental_education": parental_education,
            "family_income": family_income,
            "internet_access": internet_access,
            "previous_gpa": previous_gpa,
            "past_failures": past_failures,
            "attendance_pct": attendance,
            "internal_marks": internal_marks,
            "assignments_completed_pct": assignments,
            "study_hours_per_week": study_hours,
            "sleep_hours": sleep_hours,
            "extracurricular": extracurricular,
            "part_time_job": part_time_job,
            "tutoring": tutoring,
            "travel_time_min": travel_time,
            "final_score": final_score,
        }
    )

    # Inject a few missing values so the preprocessing step has real work to do
    for col in ["attendance_pct", "study_hours_per_week", "parental_education", "sleep_hours"]:
        idx = RNG.choice(n, size=int(n * 0.02), replace=False)
        df.loc[idx, col] = np.nan
    return df


if __name__ == "__main__":
    data = generate()
    data.to_csv(OUT, index=False)
    print(f"Saved {len(data)} rows to {OUT}")
    print(data["final_score"].describe().round(2))
