"""
Prediction service: load saved models, predict for new students, explain each prediction
and build a quantified improvement plan.
"""
import json
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from src import config as C
from src.preprocess import clean, validate_columns


class ModelNotTrainedError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def load_models():
    try:
        reg = joblib.load(C.MODEL_DIR / "best_regressor.joblib")
        cls = joblib.load(C.MODEL_DIR / "best_classifier.joblib")
        info = json.loads((C.MODEL_DIR / "model_info.json").read_text(encoding="utf-8"))
        ref = json.loads((C.MODEL_DIR / "reference_profile.json").read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise ModelNotTrainedError("Models not found – run `python run_all.py` first.") from e
    return reg, cls, info, ref


def reload_models():
    load_models.cache_clear()
    return load_models()


def _features(df: pd.DataFrame) -> pd.DataFrame:
    return clean(df.drop(columns=[C.TARGET_REG, C.TARGET_CLS], errors="ignore"))[C.ALL_FEATURES]


def predict(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy of df with predicted_score, predicted_category, confidence_pct,
    risk_probability_pct (+ actual_score/actual_category when the score is present)."""
    reg, cls, _, _ = load_models()
    problems = validate_columns(df)
    if problems:
        raise ValueError("; ".join(problems))
    X = _features(df)
    out = clean(df.drop(columns=[C.TARGET_REG, C.TARGET_CLS], errors="ignore"))
    if C.TARGET_REG in df.columns:  # keep the real score (if given) for comparison
        actual = pd.to_numeric(df[C.TARGET_REG], errors="coerce").to_numpy()
        out["actual_score"] = actual
        out["actual_category"] = [C.score_to_category(s) if pd.notna(s) else None for s in actual]
    proba = cls.predict_proba(X)
    classes = list(cls.classes_)
    out["predicted_score"] = reg.predict(X).clip(0, 100).round(1)
    out["predicted_category"] = cls.predict(X)
    out["confidence_pct"] = (proba.max(axis=1) * 100).round(1)
    out["risk_probability_pct"] = (proba[:, classes.index("At Risk")] * 100).round(1)
    return out


def predict_one(student: dict) -> dict:
    """Predict a single student given as a dict. Returns a rich result dict."""
    reg, cls, _, _ = load_models()
    X = _features(pd.DataFrame([student]))
    proba = cls.predict_proba(X)[0]
    probs = {c: float(p) for c, p in zip(cls.classes_, proba)}
    score = float(np.clip(reg.predict(X)[0], 0, 100))
    return {
        "score": round(score, 1),
        "category": str(cls.predict(X)[0]),
        "score_category": C.score_to_category(score),
        "confidence": round(max(probs.values()) * 100, 1),
        "probabilities": {c: round(probs.get(c, 0) * 100, 1) for c in C.CATEGORY_ORDER},
    }


def explain(student: dict) -> pd.DataFrame:
    """Model-agnostic explanation: for every feature, how many marks does this student's value
    add/remove compared with a *typical* student's value (all other features unchanged)?"""
    reg, _, _, ref = load_models()
    typical = ref["typical"]
    base = pd.DataFrame([student])[C.ALL_FEATURES]
    variants = pd.DataFrame([dict(student, **{f: typical[f]}) for f in C.ALL_FEATURES])
    own = reg.predict(_features(base))[0]
    swapped = reg.predict(_features(variants))
    rows = []
    for i, f in enumerate(C.ALL_FEATURES):
        rows.append({
            "feature": f,
            "label": C.FEATURE_LABELS[f],
            "value": student[f],
            "typical": typical[f],
            "impact": round(float(own - swapped[i]), 2),
        })
    out = pd.DataFrame(rows)
    out["abs"] = out["impact"].abs()
    return out.sort_values("abs", ascending=False).drop(columns="abs").reset_index(drop=True)


# Actionable changes a student can actually make: feature -> (condition, new value fn, message)
_ACTIONS = [
    ("attendance_pct", lambda v: v < 85, lambda v: 85.0, "Raise attendance from {old:.0f}% to {new:.0f}%"),
    ("internal_marks", lambda v: v < 30, lambda v: min(v + 6, 40.0), "Improve internal marks from {old:.0f} to {new:.0f} / 40"),
    ("study_hours_per_week", lambda v: v < 15, lambda v: 15.0, "Study {new:.0f} h/week instead of {old:.0f} h"),
    ("assignments_completed_pct", lambda v: v < 90, lambda v: 90.0, "Complete {new:.0f}% of assignments (now {old:.0f}%)"),
    ("sleep_hours", lambda v: v < 6.5 or v > 8.5, lambda v: 7.5, "Sleep about {new:.1f} h per night (now {old:.1f} h)"),
    ("part_time_job", lambda v: v == "Yes", lambda v: "No", "Reduce / pause the part-time job during the semester"),
    ("tutoring", lambda v: v == "No", lambda v: "Yes", "Join tutoring or a peer study group"),
]


def improvement_plan(student: dict, min_gain: float = 0.3) -> dict:
    """Simulate each actionable change and report the predicted gain in marks."""
    reg, _, _, _ = load_models()
    base_score = float(reg.predict(_features(pd.DataFrame([student])))[0])
    steps, combined = [], dict(student)
    for feat, cond, new_fn, msg in _ACTIONS:
        old = student.get(feat)
        if old is None or (isinstance(old, float) and np.isnan(old)) or not cond(old):
            continue
        new = new_fn(old)
        changed = dict(student, **{feat: new})
        gain = float(reg.predict(_features(pd.DataFrame([changed])))[0]) - base_score
        if gain >= min_gain:
            steps.append({"feature": feat, "action": msg.format(old=old if not isinstance(old, str) else 0,
                                                                 new=new if not isinstance(new, str) else 0),
                          "gain": round(gain, 1)})
            combined[feat] = new
    steps.sort(key=lambda s: s["gain"], reverse=True)
    new_score = float(np.clip(reg.predict(_features(pd.DataFrame([combined])))[0], 0, 100))
    return {
        "current_score": round(base_score, 1),
        "potential_score": round(new_score, 1),
        "current_category": C.score_to_category(base_score),
        "potential_category": C.score_to_category(new_score),
        "steps": steps,
    }


def suggestions(student: dict) -> list[str]:
    """Rule-based, human-readable advice (complements the quantified plan)."""
    tips = []
    g = student.get
    if g("attendance_pct", 100) < 75:
        tips.append(f"Attendance is {g('attendance_pct'):.0f}% – below the 75% minimum; this is strongly linked to failing.")
    if g("internal_marks", 40) < 24:
        tips.append(f"Internal marks are {g('internal_marks'):.0f}/40 – arrange mentor support before the final exam.")
    if g("study_hours_per_week", 99) < 10:
        tips.append(f"Only {g('study_hours_per_week'):.0f} study hours a week – aim for 12–15 hours.")
    if g("assignments_completed_pct", 100) < 70:
        tips.append("Many assignments are pending – target more than 80% completion.")
    if g("past_failures", 0) > 0:
        tips.append(f"{int(g('past_failures'))} past backlog(s) – arrange remedial classes for earlier subjects.")
    sleep = g("sleep_hours", 7.5)
    if sleep < 6 or sleep > 9:
        tips.append(f"Sleep is {sleep:.1f} h – 7 to 8 hours is ideal for concentration.")
    if g("part_time_job") == "Yes":
        tips.append("Part-time job may be reducing study time – consider fewer hours near exams.")
    if g("internet_access") == "No":
        tips.append("No internet at home – use the college library or lab for online resources.")
    if not tips:
        tips.append("Good habits overall – keep it up and try advanced or elective material.")
    return tips
