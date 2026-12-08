"""Unit tests – data cleaning and preprocessing (TC-02, TC-03, TC-11..TC-14)."""
import numpy as np
import pandas as pd

from src import config as C
from src.preprocess import build_preprocessor, clean, load_data, read_csv, split, validate_columns


def test_category_rule_boundaries():
    assert C.score_to_category(85) == "Excellent"
    assert C.score_to_category(84.9) == "Good"
    assert C.score_to_category(70) == "Good"
    assert C.score_to_category(69.9) == "Average"
    assert C.score_to_category(50) == "Average"
    assert C.score_to_category(49.9) == "At Risk"


def test_dataset_loads_with_expected_columns():
    df = load_data()
    assert len(df) >= 1000
    for col in C.ALL_FEATURES + [C.TARGET_REG, C.TARGET_CLS]:
        assert col in df.columns
    assert set(df[C.TARGET_CLS].unique()) <= set(C.CATEGORY_ORDER)


def test_none_is_a_category_not_missing():
    df = load_data()
    assert "None" in set(df["parental_education"].dropna())


def test_invalid_values_are_clipped(typical_student):
    s = dict(typical_student, attendance_pct=150, internal_marks=-5, previous_gpa=12)
    out = clean(pd.DataFrame([s]))
    assert out.loc[0, "attendance_pct"] == 100
    assert out.loc[0, "internal_marks"] == 0
    assert out.loc[0, "previous_gpa"] == 10


def test_unknown_category_becomes_missing(typical_student):
    out = clean(pd.DataFrame([dict(typical_student, gender="Unknown", residence=" Urban ")]))
    assert pd.isna(out.loc[0, "gender"])
    assert out.loc[0, "residence"] == "Urban"   # whitespace stripped


def test_missing_values_are_imputed(typical_student):
    rows = pd.DataFrame([typical_student, dict(typical_student, attendance_pct=np.nan, tutoring=None)])
    pre = build_preprocessor().fit(clean(rows)[C.ALL_FEATURES])
    X = pre.transform(clean(rows)[C.ALL_FEATURES])
    assert not np.isnan(X).any()


def test_validate_columns_reports_missing():
    problems = validate_columns(pd.DataFrame({"age": [20]}))
    assert problems and "Missing columns" in problems[0]


def test_validate_columns_reports_non_numeric(typical_student):
    problems = validate_columns(pd.DataFrame([dict(typical_student, attendance_pct="high")]))
    assert any("non-numeric" in p for p in problems)


def test_split_is_stratified_80_20():
    df = load_data()
    X_tr, X_te, *_rest, yc_tr, yc_te = split(df)
    assert len(X_te) == round(len(df) * C.TEST_SIZE)
    share_tr = yc_tr.value_counts(normalize=True)
    share_te = yc_te.value_counts(normalize=True)
    assert (share_tr - share_te).abs().max() < 0.02


def test_read_csv_roundtrip(tmp_path, typical_student):
    p = tmp_path / "x.csv"
    pd.DataFrame([dict(typical_student, parental_education="None")]).to_csv(p, index=False)
    assert read_csv(p).loc[0, "parental_education"] == "None"
