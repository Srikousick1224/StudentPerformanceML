import shutil
from datetime import datetime

import streamlit as st

from src import config as C
from src.preprocess import clean, read_csv, validate_columns
from src.ui import clear_caches, get_data

st.title("Data & retraining", icon=":material/database:")
st.caption("Replace the training data with your own college data and retrain all models from the browser.")

df = get_data()
k = st.columns(3)
k[0].metric("Current dataset", f"{len(df):,} students", border=True, icon=":material/table:")
k[1].metric("File", C.DATA_PATH.name, border=True, icon=":material/description:")
k[2].metric("Last modified", datetime.fromtimestamp(C.DATA_PATH.stat().st_mtime).strftime("%Y-%m-%d %H:%M"),
            border=True, icon=":material/schedule:")

with st.expander("Preview current data", icon=":material/visibility:"):
    st.dataframe(df.head(200), hide_index=True)
    st.download_button("Download full dataset", df.to_csv(index=False), "students.csv", "text/csv",
                       icon=":material/download:")

with st.container(border=True):
    st.markdown("**:material/upload: Upload a new training dataset**")
    st.caption("Needs all 17 feature columns **and** `final_score`. The current file is backed up first.")
    up = st.file_uploader("Training CSV", type="csv", label_visibility="collapsed", key="retrain_upload")
    if up is not None:
        new = read_csv(up)
        problems = validate_columns(new, need_target=True)
        if not problems and len(clean(new)) < 100:
            problems.append("At least 100 rows with a final score are needed to train reliably.")
        if problems:
            for p in problems:
                st.error(p, icon=":material/error:")
        else:
            st.success(f"File looks good: {len(new):,} rows.", icon=":material/check_circle:")
            if st.button("Use this dataset", icon=":material/save:"):
                backup = C.DATA_PATH.with_name(f"students_backup_{datetime.now():%Y%m%d_%H%M%S}.csv")
                shutil.copy(C.DATA_PATH, backup)
                new.to_csv(C.DATA_PATH, index=False)
                clear_caches()
                st.toast(f"Dataset replaced. Backup saved as {backup.name}", icon=":material/save:")
                st.rerun()

with st.container(border=True):
    st.markdown("**:material/model_training: Retrain all models**")
    st.caption("Runs EDA, tunes and compares 12 models with cross-validation and saves the best ones. "
               "Takes about 1–3 minutes.")
    with st.container(horizontal=True):
        go = st.button("Retrain now", type="primary", icon=":material/play_arrow:")
        regen = st.button("Regenerate synthetic data", icon=":material/autorenew:",
                          help="Creates a fresh synthetic dataset of 2,000 students (backs up the current one).")

    if regen:
        import subprocess
        import sys
        backup = C.DATA_PATH.with_name(f"students_backup_{datetime.now():%Y%m%d_%H%M%S}.csv")
        shutil.copy(C.DATA_PATH, backup)
        subprocess.run([sys.executable, str(C.ROOT / "data" / "generate_data.py")], check=True)
        clear_caches()
        st.toast("New synthetic dataset generated — retrain to update the models.", icon=":material/autorenew:")

    if go:
        from src.eda import run_eda
        from src.train import run_training

        with st.status("Retraining…", expanded=True) as status:
            st.write(":material/query_stats: Running exploratory analysis…")
            run_eda(get_data())
            st.write(":material/model_training: Tuning and training models…")
            meta = run_training(get_data(), progress=lambda m: None)
            clear_caches()
            status.update(label="Retraining complete", state="complete", expanded=False)
        st.success(
            f"Score model: **{meta['best_regressor']}** (R² {meta['best_regressor_r2']:.3f}) · "
            f"Category model: **{meta['best_classifier']}** (accuracy {meta['best_classifier_accuracy'] * 100:.1f}%)",
            icon=":material/check_circle:")

backups = sorted(C.DATA_PATH.parent.glob("students_backup_*.csv"), reverse=True)
if backups:
    with st.expander(f"Backups ({len(backups)})", icon=":material/history:"):
        for b in backups[:10]:
            st.caption(b.name)
