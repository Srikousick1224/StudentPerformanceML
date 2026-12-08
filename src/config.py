"""Central configuration: paths, feature lists, labels, category rules, colours."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "students.csv"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"
DIAGRAM_DIR = ROOT / "docs" / "diagrams"

for d in (MODEL_DIR, REPORT_DIR, FIG_DIR, DIAGRAM_DIR):
    d.mkdir(parents=True, exist_ok=True)

ID_COL = "student_id"
TARGET_REG = "final_score"
TARGET_CLS = "performance_category"

NUMERIC_FEATURES = [
    "age",
    "previous_gpa",
    "past_failures",
    "attendance_pct",
    "internal_marks",
    "assignments_completed_pct",
    "study_hours_per_week",
    "sleep_hours",
    "travel_time_min",
]

CATEGORICAL_FEATURES = [
    "gender",
    "residence",
    "parental_education",
    "family_income",
    "internet_access",
    "extracurricular",
    "part_time_job",
    "tutoring",
]

ALL_FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

FEATURE_LABELS = {
    "age": "Age",
    "previous_gpa": "Previous GPA",
    "past_failures": "Past failures",
    "attendance_pct": "Attendance %",
    "internal_marks": "Internal marks",
    "assignments_completed_pct": "Assignments completed %",
    "study_hours_per_week": "Study hours / week",
    "sleep_hours": "Sleep hours",
    "travel_time_min": "Travel time (min)",
    "gender": "Gender",
    "residence": "Residence",
    "parental_education": "Parental education",
    "family_income": "Family income",
    "internet_access": "Internet access",
    "extracurricular": "Extracurricular",
    "part_time_job": "Part-time job",
    "tutoring": "Tutoring",
}

CATEGORY_ORDER = ["At Risk", "Average", "Good", "Excellent"]
CATEGORY_COLORS = {
    "At Risk": "#DC2626",
    "Average": "#F59E0B",
    "Good": "#3B82F6",
    "Excellent": "#16A34A",
}
CATEGORY_THRESHOLDS = {"Excellent": 85, "Good": 70, "Average": 50}  # At Risk below 50
PASS_MARK = 50

# Allowed values (used by the web form and validation)
CATEGORY_CHOICES = {
    "gender": ["Male", "Female"],
    "residence": ["Urban", "Rural"],
    "parental_education": ["None", "School", "Graduate", "Postgraduate"],
    "family_income": ["Low", "Medium", "High"],
    "internet_access": ["Yes", "No"],
    "extracurricular": ["Yes", "No"],
    "part_time_job": ["Yes", "No"],
    "tutoring": ["Yes", "No"],
}

# Valid ranges for numeric inputs (used by cleaning + form)
NUMERIC_RANGES = {
    "age": (15, 30),
    "previous_gpa": (0.0, 10.0),
    "past_failures": (0, 5),
    "attendance_pct": (0.0, 100.0),
    "internal_marks": (0.0, 40.0),
    "assignments_completed_pct": (0.0, 100.0),
    "study_hours_per_week": (0.0, 80.0),
    "sleep_hours": (0.0, 14.0),
    "travel_time_min": (0.0, 240.0),
}

RANDOM_STATE = 42
TEST_SIZE = 0.2
CV_FOLDS = 5


def score_to_category(score: float) -> str:
    if score >= CATEGORY_THRESHOLDS["Excellent"]:
        return "Excellent"
    if score >= CATEGORY_THRESHOLDS["Good"]:
        return "Good"
    if score >= CATEGORY_THRESHOLDS["Average"]:
        return "Average"
    return "At Risk"
