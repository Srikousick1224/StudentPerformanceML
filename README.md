<div align="center">
  <img src="assets/logo.svg" alt="EduPredict — Student achievement AI" width="260" />
  <h1>EduPredict</h1>
  <p><strong>Know who needs help — before the exam.</strong></p>
  <p>A Streamlit machine-learning app for predicting student outcomes, understanding risk factors, and turning predictions into practical support plans.</p>

  <p>
    <a href="https://github.com/Srikousick1224/StudentPerformanceML"><strong>View the repository</strong></a>
    &nbsp;·&nbsp;
    <a href="#quick-start">Run the app ↓</a>
    &nbsp;·&nbsp;
    <a href="#explore-the-app">Explore the app</a>
    &nbsp;·&nbsp;
    <a href="#how-it-works">How it works</a>
  </p>

  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10 or newer" />
    <img src="https://img.shields.io/badge/Streamlit-app-FF4B4B?logo=streamlit&logoColor=white" alt="Built with Streamlit" />
    <img src="https://img.shields.io/badge/scikit--learn-ML-F7931E?logo=scikitlearn&logoColor=white" alt="Machine learning with scikit-learn" />
    <img src="https://img.shields.io/badge/tests-38%20passed-2EA44F?logo=pytest&logoColor=white" alt="38 tests passed" />
  </p>
</div>

<p align="center">
  <img src="docs/screenshots/01_home.png" alt="EduPredict home page showing student risk and model performance metrics" width="100%" />
</p>

<p align="center"><em>One place to explore a class, predict outcomes, and plan student support.</em></p>

## At a glance

EduPredict uses academic history, attendance, study habits, and student context to estimate a **final score (0–100)** and a **performance category** before the final exam. Each prediction comes with contributing factors and a personalized improvement plan.

| Final score prediction | At-Risk detection | Students in demo data | Model evaluation |
|:--:|:--:|:--:|:--:|
| **R² 0.863** | **96% caught** | **2,000** | **400 unseen students** |
| Average error **±3.3 marks** | Category model accuracy **72.5%** | Synthetic, reproducible dataset | 80/20 train/test split |

> **A note on the data:** the bundled student dataset is synthetic. The results shown here describe this project’s evaluation and are not a guarantee of real-world performance.

## Explore the app

The app has nine pages for class-level analysis and individual student support. Open a preview below to see the current interface.

<details>
<summary><strong>🏠 Home · Class dashboard · Student profile</strong></summary>
<br />

| Home | Class dashboard | Student profile |
|---|---|---|
| Overview, key metrics, and shortcuts | Class filters, charts, and an At-Risk watch list | A student’s prediction, reasons, and improvement plan |
| [Open page code](app_pages/home.py) | [Open page code](app_pages/dashboard.py) | [Open page code](app_pages/student_profile.py) |

<p><img src="docs/screenshots/02_dashboard.png" alt="Class dashboard with score and category charts" width="100%" /></p>
</details>

<details>
<summary><strong>📊 Data insights · Predict a student · Batch prediction</strong></summary>
<br />

| Data insights | Predict a student | Batch prediction |
|---|---|---|
| Explore distributions, correlations, and group comparisons | Try a score, category, explanation, and what-if changes | Upload a class CSV and download predictions |
| [Open page code](app_pages/insights.py) | [Open page code](app_pages/predict_student.py) | [Open page code](app_pages/batch.py) |

<p><img src="docs/screenshots/05_predict_student.png" alt="Individual student prediction with explanation and support suggestions" width="100%" /></p>
</details>

<details>
<summary><strong>🧪 Model performance · Data & retraining · About</strong></summary>
<br />

| Model performance | Data & retraining | About |
|---|---|---|
| Compare 12 models and inspect evaluation results | Upload a dataset and retrain models in the app | Project summary and design diagrams |
| [Open page code](app_pages/model_performance.py) | [Open page code](app_pages/retrain.py) | [Open page code](app_pages/about.py) |

<p><img src="docs/screenshots/07_model_performance.png" alt="Model comparison and evaluation page" width="100%" /></p>
</details>

<details>
<summary><strong>🖼️ Browse all nine page screenshots</strong></summary>
<br />

<details><summary>01 · Home</summary><br /><img src="docs/screenshots/01_home.png" alt="Home page" width="100%" /></details>
<details><summary>02 · Class dashboard</summary><br /><img src="docs/screenshots/02_dashboard.png" alt="Class dashboard" width="100%" /></details>
<details><summary>03 · Student profile</summary><br /><img src="docs/screenshots/03_student_profile.png" alt="Student profile" width="100%" /></details>
<details><summary>04 · Data insights</summary><br /><img src="docs/screenshots/04_data_insights.png" alt="Data insights" width="100%" /></details>
<details><summary>05 · Predict a student</summary><br /><img src="docs/screenshots/05_predict_student.png" alt="Predict a student" width="100%" /></details>
<details><summary>06 · Batch prediction</summary><br /><img src="docs/screenshots/06_batch_prediction.png" alt="Batch prediction" width="100%" /></details>
<details><summary>07 · Model performance</summary><br /><img src="docs/screenshots/07_model_performance.png" alt="Model performance" width="100%" /></details>
<details><summary>08 · Data & retraining</summary><br /><img src="docs/screenshots/08_retrain.png" alt="Data and retraining" width="100%" /></details>
<details><summary>09 · About the project</summary><br /><img src="docs/screenshots/09_about.png" alt="About the project" width="100%" /></details>
</details>

## How it works

```mermaid
flowchart LR
    A[Student records<br/>17 input features] --> B[Clean and validate]
    B --> C[Preprocess features]
    C --> D[Score model<br/>Ridge regression]
    C --> E[Category model<br/>Logistic regression]
    D --> F[Predicted final score]
    E --> G[Performance category]
    F --> H[Reasons and improvement plan]
    G --> H
    H --> I[Teacher reviews and supports]
```

The category thresholds are **At Risk** below 50, **Average** from 50, **Good** from 70, and **Excellent** from 85. The app also includes a model comparison and retraining workflow.

## Quick start

### 1. Get the project and install dependencies

```bash
git clone https://github.com/Srikousick1224/StudentPerformanceML.git
cd StudentPerformanceML
python -m venv .venv
```

Activate the environment, then install the requirements:

<details>
<summary>Windows PowerShell</summary>

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
</details>

<details>
<summary>macOS / Linux</summary>

```bash
source .venv/bin/activate
pip install -r requirements.txt
```
</details>

### 2. Launch EduPredict

```bash
streamlit run app.py
```

Streamlit prints a local URL in the terminal, usually **http://localhost:8501**. Open it in your browser to use the app.

<details>
<summary><strong>First run or retraining from source</strong></summary>
<br />

The repository includes the demo data and trained model files. To rebuild the data, analysis, and models, run:

```bash
python run_all.py
```

On Windows, `setup_and_train.bat` prepares the environment and trains the models; `run_app.bat` starts Streamlit.
</details>

## Performance categories

| Category | Predicted score |
|---|---:|
| 🟢 Excellent | 85 and above |
| 🔵 Good | 70–84 |
| 🟡 Average | 50–69 |
| 🔴 At Risk | Below 50 |

## Project map

| Path | Purpose |
|---|---|
| [`app.py`](app.py) | Streamlit entry point and page navigation |
| [`app_pages/`](app_pages/) | Nine analysis, prediction, and project pages |
| [`src/preprocess.py`](src/preprocess.py) | Data validation and preprocessing pipeline |
| [`src/train.py`](src/train.py) | Model training, tuning, and evaluation |
| [`src/predict.py`](src/predict.py) | Predictions, explanations, and improvement plans |
| [`data/`](data/) · [`models/`](models/) | Demo dataset and trained model artifacts |
| [`docs/`](docs/) · [`reports/`](reports/) | Screenshots, diagrams, project report, and evaluation outputs |
| [`tests/`](tests/) | Automated project tests |

## Built with

`Python` · `Streamlit` · `pandas` · `NumPy` · `scikit-learn` · `Matplotlib` · `Altair`

<p align="center"><a href="#top">Back to top ↑</a></p>
