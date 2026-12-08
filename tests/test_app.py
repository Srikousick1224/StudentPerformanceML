"""Headless UI tests for every page of the Streamlit app (TC-21..TC-30)."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PAGES = ["home", "dashboard", "student_profile", "insights", "predict_student", "batch",
         "model_performance", "retrain", "about"]


def _open(page: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=60).run()
    if page != "home":
        at.switch_page(f"app_pages/{page}.py").run()
    return at


@pytest.mark.parametrize("page", PAGES)
def test_page_renders_without_errors(page):
    at = _open(page)
    assert not at.exception, at.exception
    assert len(at.title) >= 1


def test_home_shows_kpis():
    at = _open("home")
    labels = [m.label for m in at.metric]
    assert "Students analysed" in labels and "At-Risk students caught" in labels


def test_predict_form_flow():
    at = _open("predict_student")
    at.button[0].click().run()          # form submit button
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Model confidence" in labels
    assert "Simulated score" in labels   # what-if simulator rendered


def test_dashboard_filter_empty_state():
    at = _open("dashboard")
    at.pills(key="dash_gender").set_value([]).run()
    assert not at.exception
    assert at.warning, "empty filter should show a warning"


def test_student_profile_lookup():
    at = _open("student_profile")
    sid = at.selectbox(key="profile_id").options[3]
    at.selectbox(key="profile_id").set_value(sid.split(" · ")[0]).run()
    assert not at.exception
    assert any(sid.split(" · ")[0] in s.value for s in at.subheader)
