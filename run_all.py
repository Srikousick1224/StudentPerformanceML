"""
One command to run the whole pipeline:
dataset -> exploratory analysis -> model training & tuning -> design diagrams.

    python run_all.py                 # use existing data/students.csv
    python run_all.py --regenerate    # create a fresh synthetic dataset first
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from src import config as C  # noqa: E402

if __name__ == "__main__":
    t0 = time.time()
    if not C.DATA_PATH.exists() or "--regenerate" in sys.argv:
        print("=== Step 1/4: Generating dataset ===")
        subprocess.run([sys.executable, str(ROOT / "data" / "generate_data.py")], check=True)
    else:
        print(f"=== Step 1/4: Using existing dataset {C.DATA_PATH.name} ===")

    from src.diagrams import run_all as make_diagrams
    from src.eda import run_eda
    from src.train import run_training

    print("\n=== Step 2/4: Exploratory data analysis ===")
    print(run_eda())

    print("\n=== Step 3/4: Model training, tuning & evaluation (1-3 min) ===")
    run_training()

    print("\n=== Step 4/4: System design diagrams ===")
    print(", ".join(make_diagrams()))

    print(f"\nDone in {time.time() - t0:.0f}s.")
    print(f"  Charts:   {C.FIG_DIR}\n  Diagrams: {C.DIAGRAM_DIR}\n  Models:   {C.MODEL_DIR}")
    print("Next:  streamlit run app.py")
