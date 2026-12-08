"""Data loading, validation, cleaning and the scikit-learn preprocessing pipeline."""
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src import config as C


def read_csv(path_or_buffer) -> pd.DataFrame:
    # keep_default_na=False so the category value "None" (parental education) is not read as NaN
    return pd.read_csv(path_or_buffer, keep_default_na=False, na_values=["", "NA", "NaN", "nan"])


def load_data(path=C.DATA_PATH) -> pd.DataFrame:
    return clean(read_csv(path).drop_duplicates())


def validate_columns(df: pd.DataFrame, need_target: bool = False) -> list[str]:
    """Return a list of problems (empty list = OK)."""
    problems = []
    required = C.ALL_FEATURES + ([C.TARGET_REG] if need_target else [])
    missing = [c for c in required if c not in df.columns]
    if missing:
        problems.append("Missing columns: " + ", ".join(missing))
    for col in C.NUMERIC_FEATURES + ([C.TARGET_REG] if need_target else []):
        if col in df.columns and not pd.api.types.is_numeric_dtype(df[col]):
            coerced = pd.to_numeric(df[col], errors="coerce")
            bad = coerced.isna() & df[col].notna()
            if bad.any():
                problems.append(f"Column '{col}' has {int(bad.sum())} non-numeric value(s)")
    return problems


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Cleaning shared by training and prediction (row count is preserved, except
    training rows without a target)."""
    df = df.copy()
    for col in C.NUMERIC_FEATURES + [C.TARGET_REG]:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    for col, (lo, hi) in C.NUMERIC_RANGES.items():
        if col in df:
            df[col] = df[col].clip(lo, hi)
    for col in C.CATEGORICAL_FEATURES:
        if col in df:
            vals = df[col].map(lambda v: v.strip() if isinstance(v, str) else v).astype(object)
            # unknown / missing -> np.nan (imputed later)
            df[col] = vals.where(vals.isin(C.CATEGORY_CHOICES[col]), np.nan)
    if C.TARGET_REG in df:
        df[C.TARGET_REG] = df[C.TARGET_REG].clip(0, 100)
        df = df.dropna(subset=[C.TARGET_REG])
        df[C.TARGET_CLS] = df[C.TARGET_REG].apply(C.score_to_category)
    return df


def build_preprocessor() -> ColumnTransformer:
    numeric = Pipeline(
        [("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]
    )
    categorical = Pipeline(
        [
            ("impute", SimpleImputer(strategy="most_frequent")),
            ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    return ColumnTransformer(
        [("num", numeric, C.NUMERIC_FEATURES), ("cat", categorical, C.CATEGORICAL_FEATURES)]
    )


def split(df: pd.DataFrame):
    X = df[C.ALL_FEATURES]
    y_reg = df[C.TARGET_REG]
    y_cls = df[C.TARGET_CLS]
    return train_test_split(
        X, y_reg, y_cls,
        test_size=C.TEST_SIZE,
        random_state=C.RANDOM_STATE,
        stratify=y_cls,
    )


def reference_profile(X: pd.DataFrame) -> dict:
    """Typical student (median / most common value) – used for explanations."""
    prof = {}
    for col in C.NUMERIC_FEATURES:
        prof[col] = float(X[col].median())
    for col in C.CATEGORICAL_FEATURES:
        prof[col] = str(X[col].mode(dropna=True).iloc[0])
    return prof
