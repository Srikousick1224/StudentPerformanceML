"""Model & prediction tests (TC-04..TC-10, TC-15..TC-20)."""
import json

import pandas as pd
import pytest

from src import config as C
from src.predict import explain, improvement_plan, load_models, predict, predict_one, suggestions
from src.preprocess import load_data


def test_saved_models_and_metadata_exist():
    for name in ["best_regressor.joblib", "best_classifier.joblib", "model_info.json", "reference_profile.json"]:
        assert (C.MODEL_DIR / name).exists(), name
    info = json.loads((C.MODEL_DIR / "model_info.json").read_text())
    assert info["test_size"] > 0 and info["train_size"] > info["test_size"]


def test_model_quality_thresholds():
    """Acceptance criteria from the project plan."""
    info = load_models()[2]
    assert info["best_regressor_r2"] >= 0.80
    assert info["best_regressor_mae"] <= 5
    assert info["best_classifier_accuracy"] >= 0.65
    assert info["best_classifier_at_risk_recall"] >= 0.70


def test_strong_student_predicted_high(strong_student):
    r = predict_one(strong_student)
    assert r["score"] >= 75
    assert r["category"] in ("Good", "Excellent")


def test_weak_student_predicted_at_risk(weak_student):
    r = predict_one(weak_student)
    assert r["score"] < 50
    assert r["category"] == "At Risk"


def test_probabilities_sum_to_100(typical_student):
    p = predict_one(typical_student)["probabilities"]
    assert set(p) == set(C.CATEGORY_ORDER)
    assert abs(sum(p.values()) - 100) < 0.5


def test_score_is_within_0_100(weak_student):
    extreme = dict(weak_student, previous_gpa=0, internal_marks=0, attendance_pct=0)
    assert 0 <= predict_one(extreme)["score"] <= 100


def test_more_attendance_never_lowers_score(typical_student):
    low = predict_one(dict(typical_student, attendance_pct=55))["score"]
    high = predict_one(dict(typical_student, attendance_pct=95))["score"]
    assert high > low


def test_batch_prediction_keeps_rows_and_actuals():
    df = load_data().head(300)
    out = predict(df)
    assert len(out) == 300
    for col in ["predicted_score", "predicted_category", "confidence_pct", "risk_probability_pct",
                "actual_score", "actual_category"]:
        assert col in out
    assert (out.actual_category == out.predicted_category).mean() > 0.6


def test_batch_without_score_column():
    df = load_data().head(20).drop(columns=[C.TARGET_REG, C.TARGET_CLS])
    out = predict(df)
    assert len(out) == 20 and "actual_score" not in out


def test_batch_missing_column_raises():
    df = load_data().head(5).drop(columns=["attendance_pct"])
    with pytest.raises(ValueError, match="attendance_pct"):
        predict(df)


def test_batch_with_missing_values(typical_student):
    rows = pd.DataFrame([typical_student, dict(typical_student, attendance_pct=None, gender=None)])
    out = predict(rows)
    assert out.predicted_score.notna().all()


def test_explanation_covers_all_features(weak_student):
    e = explain(weak_student)
    assert set(e.feature) == set(C.ALL_FEATURES)
    top = e.iloc[0]
    assert top.impact < 0   # strongest factor pulls a weak student down


def test_improvement_plan_increases_score(weak_student):
    plan = improvement_plan(weak_student)
    assert plan["steps"], "weak student should get suggestions"
    assert plan["potential_score"] > plan["current_score"]
    assert all(s["gain"] > 0 for s in plan["steps"])


def test_no_plan_needed_for_strong_student(strong_student):
    plan = improvement_plan(strong_student)
    assert len(plan["steps"]) <= 2


def test_suggestions_text(weak_student, strong_student):
    weak = " ".join(suggestions(weak_student))
    assert "Attendance" in weak and "Internal marks" in weak
    assert "Good habits" in suggestions(strong_student)[0]
