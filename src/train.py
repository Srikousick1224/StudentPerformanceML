"""
Train, tune, cross-validate and compare models for both tasks; save the best ones.

Task A  Regression      -> final_score (0-100)
Task B  Classification  -> performance_category (At Risk / Average / Good / Excellent)
"""
import json
import time
from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import (
    GradientBoostingClassifier, GradientBoostingRegressor,
    RandomForestClassifier, RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    ConfusionMatrixDisplay, accuracy_score, auc, classification_report, f1_score,
    mean_absolute_error, mean_squared_error, precision_score, r2_score, recall_score, roc_curve,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, learning_curve
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import label_binarize
from sklearn.svm import SVC, SVR
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor

from src import config as C
from src.plotting import PRIMARY, ACCENT, MUTED, plt, save, category_colors
from src.preprocess import build_preprocessor, load_data, reference_profile, split

RS = C.RANDOM_STATE

# name -> (estimator, param grid or None).  Grid keys use the "model__" pipeline prefix.
REGRESSORS = {
    "Linear Regression": (LinearRegression(), None),
    "Ridge Regression": (Ridge(), {"model__alpha": [0.1, 1, 10, 30]}),
    "Decision Tree": (DecisionTreeRegressor(random_state=RS),
                      {"model__max_depth": [4, 6, 8], "model__min_samples_leaf": [5, 20]}),
    "Random Forest": (RandomForestRegressor(n_estimators=250, random_state=RS, n_jobs=-1),
                      {"model__max_depth": [None, 12], "model__min_samples_leaf": [1, 4]}),
    "Gradient Boosting": (GradientBoostingRegressor(random_state=RS),
                          {"model__n_estimators": [200, 400], "model__learning_rate": [0.05, 0.1],
                           "model__max_depth": [2, 3]}),
    "SVR": (SVR(), {"model__C": [3, 10, 30], "model__epsilon": [0.5, 1.0]}),
}

CLASSIFIERS = {
    "Logistic Regression": (LogisticRegression(max_iter=3000),
                            {"model__C": [0.3, 1, 3, 10], "model__class_weight": [None, "balanced"]}),
    "Decision Tree": (DecisionTreeClassifier(random_state=RS),
                      {"model__max_depth": [4, 6, 8], "model__class_weight": [None, "balanced"]}),
    "Random Forest": (RandomForestClassifier(n_estimators=250, random_state=RS, n_jobs=-1),
                      {"model__min_samples_leaf": [1, 4], "model__class_weight": [None, "balanced_subsample"]}),
    "Gradient Boosting": (GradientBoostingClassifier(random_state=RS),
                          {"model__n_estimators": [150, 300], "model__learning_rate": [0.05, 0.1],
                           "model__max_depth": [2]}),
    "SVM": (CalibratedClassifierCV(SVC(random_state=RS), ensemble=False),
            {"model__estimator__C": [1, 5, 20], "model__estimator__class_weight": [None, "balanced"]}),
    "KNN": (KNeighborsClassifier(), {"model__n_neighbors": [9, 15, 25], "model__weights": ["uniform", "distance"]}),
}


def _pipe(model):
    return Pipeline([("prep", build_preprocessor()), ("model", model)])


def _fit(name, model, grid, X, y, scoring, cv):
    """Grid-search (if a grid is given) or plain CV; returns fitted pipe, cv score, params."""
    pipe = _pipe(model)
    if grid:
        gs = GridSearchCV(pipe, grid, scoring=scoring, cv=cv, n_jobs=-1)
        gs.fit(X, y)
        params = {k.replace("model__", "").replace("estimator__", ""): v for k, v in gs.best_params_.items()}
        return gs.best_estimator_, gs.best_score_, params
    score = cross_val_score(pipe, X, y, scoring=scoring, cv=cv, n_jobs=-1).mean()
    pipe.fit(X, y)
    return pipe, score, {}


def train_regression(X_tr, X_te, y_tr, y_te):
    rows, fitted = [], {}
    for name, (model, grid) in REGRESSORS.items():
        t0 = time.time()
        pipe, cv_score, params = _fit(name, model, grid, X_tr, y_tr, "r2", C.CV_FOLDS)
        pred = pipe.predict(X_te)
        rows.append({
            "Model": name,
            "CV R2": cv_score,
            "Test MAE": mean_absolute_error(y_te, pred),
            "Test RMSE": float(np.sqrt(mean_squared_error(y_te, pred))),
            "Test R2": r2_score(y_te, pred),
            "Best params": json.dumps(params) if params else "default",
            "Train time (s)": round(time.time() - t0, 1),
        })
        fitted[name] = pipe
        print(f"  [REG] {name:<20} CV R2={cv_score:.3f}  Test R2={rows[-1]['Test R2']:.3f}  "
              f"MAE={rows[-1]['Test MAE']:.2f}")
    # Rank by cross-validated score (more reliable than one test split)
    res = pd.DataFrame(rows).sort_values("CV R2", ascending=False).reset_index(drop=True)
    return res, fitted


def train_classification(X_tr, X_te, y_tr, y_te):
    rows, fitted = [], {}
    cv = StratifiedKFold(C.CV_FOLDS, shuffle=True, random_state=RS)
    for name, (model, grid) in CLASSIFIERS.items():
        t0 = time.time()
        pipe, cv_score, params = _fit(name, model, grid, X_tr, y_tr, "f1_macro", cv)
        pred = pipe.predict(X_te)
        risk_recall = recall_score(y_te, pred, labels=["At Risk"], average="macro", zero_division=0)
        rows.append({
            "Model": name,
            "CV F1 (macro)": cv_score,
            "Test Accuracy": accuracy_score(y_te, pred),
            "Precision (w)": precision_score(y_te, pred, average="weighted", zero_division=0),
            "Recall (w)": recall_score(y_te, pred, average="weighted", zero_division=0),
            "F1 (weighted)": f1_score(y_te, pred, average="weighted"),
            "F1 (macro)": f1_score(y_te, pred, average="macro"),
            "At-Risk recall": risk_recall,
            "Best params": json.dumps(params) if params else "default",
            "Train time (s)": round(time.time() - t0, 1),
        })
        fitted[name] = pipe
        print(f"  [CLS] {name:<20} CV F1m={cv_score:.3f}  Acc={rows[-1]['Test Accuracy']:.3f}  "
              f"F1m={rows[-1]['F1 (macro)']:.3f}  AtRisk-recall={risk_recall:.2f}")
    res = pd.DataFrame(rows).sort_values("CV F1 (macro)", ascending=False).reset_index(drop=True)
    return res, fitted


def feature_importance(pipe, X_te, y_te, scoring):
    r = permutation_importance(pipe, X_te, y_te, n_repeats=10, random_state=RS, scoring=scoring, n_jobs=-1)
    return (
        pd.DataFrame({"feature": X_te.columns, "importance": r.importances_mean, "std": r.importances_std})
        .sort_values("importance", ascending=False)
        .reset_index(drop=True)
    )


# ------------------------------------------------------------------ figures
def _plot_comparison(reg_res, cls_res):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    r = reg_res.sort_values("Test R2")
    axes[0].barh(r["Model"], r["Test R2"], color=PRIMARY)
    axes[0].set_title("Regression models — test R²")
    c = cls_res.sort_values("F1 (macro)")
    axes[1].barh(c["Model"], c["F1 (macro)"], color=ACCENT, label="Macro F1")
    axes[1].set_title("Classification models — test macro F1")
    for ax, vals in ((axes[0], r["Test R2"]), (axes[1], c["F1 (macro)"])):
        for i, v in enumerate(vals):
            ax.text(v + 0.01, i, f"{v:.3f}", va="center", fontsize=9)
        ax.set_xlim(0, 1.08)
        ax.grid(axis="y", visible=False)
    save("07_model_comparison.png")


def _plot_actual_vs_pred(model, X_te, y_te):
    pred = model.predict(X_te)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    axes[0].scatter(y_te, pred, s=10, alpha=0.55, color=PRIMARY)
    lo, hi = min(y_te.min(), pred.min()) - 2, max(y_te.max(), pred.max()) + 2
    axes[0].plot([lo, hi], [lo, hi], "--", color="#DC2626", lw=1.2, label="Perfect prediction")
    axes[0].set_xlabel("Actual score"); axes[0].set_ylabel("Predicted score")
    axes[0].set_title("Actual vs predicted final score"); axes[0].legend()
    resid = y_te - pred
    axes[1].hist(resid, bins=30, color=ACCENT, edgecolor="white")
    axes[1].axvline(0, color="#DC2626", lw=1.2)
    axes[1].set_xlabel("Error (actual − predicted)"); axes[1].set_ylabel("Students")
    axes[1].set_title(f"Prediction errors (mean {resid.mean():+.2f}, sd {resid.std():.2f})")
    save("08_actual_vs_predicted.png")


def _plot_confusion(model, X_te, y_te):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for ax, norm, title in ((axes[0], None, "Counts"), (axes[1], "true", "Normalised by actual class")):
        ConfusionMatrixDisplay.from_estimator(
            model, X_te, y_te, labels=C.CATEGORY_ORDER, cmap="Blues", ax=ax, colorbar=False,
            normalize=norm, values_format=".2f" if norm else "d",
        )
        ax.set_title(f"Confusion matrix — {title}"); ax.grid(False)
    save("09_confusion_matrix.png")


def _plot_importance(imp):
    top = imp.head(12).iloc[::-1]
    labels = [C.FEATURE_LABELS.get(f, f) for f in top["feature"]]
    plt.figure(figsize=(8, 5.2))
    plt.barh(labels, top["importance"], xerr=top["std"], color=PRIMARY, ecolor=MUTED)
    plt.xlabel("Drop in R² when the feature is shuffled")
    plt.title("Most important factors (permutation importance)")
    plt.grid(axis="y", visible=False)
    save("10_feature_importance.png")


def _plot_roc(model, X_te, y_te):
    classes = list(model.classes_)
    proba = model.predict_proba(X_te)
    y_bin = label_binarize(y_te, classes=classes)
    plt.figure(figsize=(6.4, 5.4))
    for cat in C.CATEGORY_ORDER:
        i = classes.index(cat)
        fpr, tpr, _ = roc_curve(y_bin[:, i], proba[:, i])
        plt.plot(fpr, tpr, color=C.CATEGORY_COLORS[cat], lw=2, label=f"{cat} (AUC {auc(fpr, tpr):.3f})")
    plt.plot([0, 1], [0, 1], "--", color=MUTED, lw=1)
    plt.xlabel("False positive rate"); plt.ylabel("True positive rate")
    plt.title("ROC curves — one vs rest"); plt.legend(loc="lower right")
    save("11_roc_curves.png")


def _plot_learning_curve(model, X, y):
    sizes, tr, va = learning_curve(model, X, y, cv=C.CV_FOLDS, scoring="r2",
                                   train_sizes=np.linspace(0.1, 1.0, 6), n_jobs=-1)
    plt.figure(figsize=(6.8, 4.6))
    for scores, color, label in ((tr, PRIMARY, "Training"), (va, ACCENT, "Cross-validation")):
        m, s = scores.mean(1), scores.std(1)
        plt.plot(sizes, m, "o-", color=color, label=label)
        plt.fill_between(sizes, m - s, m + s, color=color, alpha=0.15)
    plt.xlabel("Training examples"); plt.ylabel("R²"); plt.ylim(0.5, 1.0)
    plt.title("Learning curve (best regression model)"); plt.legend()
    save("12_learning_curve.png")


def _plot_class_report(report: dict):
    rows = [(c, report[c]["precision"], report[c]["recall"], report[c]["f1-score"]) for c in C.CATEGORY_ORDER]
    x = np.arange(len(rows)); w = 0.26
    plt.figure(figsize=(8, 4.4))
    for k, (lbl, color) in enumerate((("Precision", PRIMARY), ("Recall", ACCENT), ("F1", "#16A34A"))):
        vals = [r[k + 1] for r in rows]
        plt.bar(x + (k - 1) * w, vals, w, label=lbl, color=color)
        for xi, v in zip(x + (k - 1) * w, vals):
            plt.text(xi, v + 0.01, f"{v:.2f}", ha="center", fontsize=7)
    plt.xticks(x, [r[0] for r in rows]); plt.ylim(0, 1.1)
    plt.title("Per-category performance (best classifier)"); plt.legend(ncol=3, loc="upper center")
    plt.grid(axis="x", visible=False)
    save("13_per_class_metrics.png")


# ------------------------------------------------------------------ main
def run_training(df: pd.DataFrame | None = None, progress=print):
    df = load_data() if df is None else df
    X_tr, X_te, yr_tr, yr_te, yc_tr, yc_te = split(df)
    progress(f"Train: {len(X_tr)}  Test: {len(X_te)}")

    progress("Training & tuning regression models...")
    reg_res, reg_models = train_regression(X_tr, X_te, yr_tr, yr_te)
    progress("Training & tuning classification models...")
    cls_res, cls_models = train_classification(X_tr, X_te, yc_tr, yc_te)

    best_reg_name, best_cls_name = reg_res.loc[0, "Model"], cls_res.loc[0, "Model"]
    best_reg, best_cls = reg_models[best_reg_name], cls_models[best_cls_name]

    progress("Computing feature importance & charts...")
    imp = feature_importance(best_reg, X_te, yr_te, "r2")
    _plot_comparison(reg_res, cls_res)
    _plot_actual_vs_pred(best_reg, X_te, yr_te)
    _plot_confusion(best_cls, X_te, yc_te)
    _plot_importance(imp)
    _plot_roc(best_cls, X_te, yc_te)
    _plot_learning_curve(best_reg, X_tr, yr_tr)
    rep_dict = classification_report(yc_te, best_cls.predict(X_te), labels=C.CATEGORY_ORDER, output_dict=True)
    _plot_class_report(rep_dict)

    joblib.dump(best_reg, C.MODEL_DIR / "best_regressor.joblib")
    joblib.dump(best_cls, C.MODEL_DIR / "best_classifier.joblib")
    reg_res.to_csv(C.REPORT_DIR / "regression_results.csv", index=False)
    cls_res.to_csv(C.REPORT_DIR / "classification_results.csv", index=False)
    imp.to_csv(C.REPORT_DIR / "feature_importance.csv", index=False)
    report_txt = classification_report(yc_te, best_cls.predict(X_te), labels=C.CATEGORY_ORDER, digits=3)
    (C.REPORT_DIR / "classification_report.txt").write_text(report_txt, encoding="utf-8")

    # reference profile + value ranges for explanations and the UI
    ranges = {c: [float(df[c].min()), float(df[c].max())] for c in C.NUMERIC_FEATURES}
    (C.MODEL_DIR / "reference_profile.json").write_text(
        json.dumps({"typical": reference_profile(X_tr), "ranges": ranges}, indent=2), encoding="utf-8")

    reg0, cls0 = reg_res.loc[0], cls_res.loc[0]
    meta = {
        "trained_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "dataset_rows": int(len(df)),
        "train_size": int(len(X_tr)),
        "test_size": int(len(X_te)),
        "cv_folds": C.CV_FOLDS,
        "best_regressor": best_reg_name,
        "best_regressor_params": reg0["Best params"],
        "best_regressor_cv_r2": round(float(reg0["CV R2"]), 4),
        "best_regressor_r2": round(float(reg0["Test R2"]), 4),
        "best_regressor_mae": round(float(reg0["Test MAE"]), 3),
        "best_regressor_rmse": round(float(reg0["Test RMSE"]), 3),
        "best_classifier": best_cls_name,
        "best_classifier_params": cls0["Best params"],
        "best_classifier_cv_f1_macro": round(float(cls0["CV F1 (macro)"]), 4),
        "best_classifier_accuracy": round(float(cls0["Test Accuracy"]), 4),
        "best_classifier_f1": round(float(cls0["F1 (weighted)"]), 4),
        "best_classifier_f1_macro": round(float(cls0["F1 (macro)"]), 4),
        "best_classifier_at_risk_recall": round(float(cls0["At-Risk recall"]), 4),
        "top_features": imp["feature"].head(5).tolist(),
    }
    (C.MODEL_DIR / "model_info.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    show = ["Model", "CV R2", "Test MAE", "Test RMSE", "Test R2"]
    progress("\nRegression results:\n" + reg_res[show].round(4).to_string(index=False))
    show = ["Model", "CV F1 (macro)", "Test Accuracy", "F1 (weighted)", "F1 (macro)", "At-Risk recall"]
    progress("\nClassification results:\n" + cls_res[show].round(4).to_string(index=False))
    progress("\nClassification report (best):\n" + report_txt)
    progress("Best models: " + json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    run_training()
