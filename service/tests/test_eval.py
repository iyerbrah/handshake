"""The eval must score 100%: every expected fact, flag and finding, and nothing extra."""

import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app

RUN_EVAL = Path(__file__).resolve().parents[1] / "eval" / "run_eval.py"


def load_eval():
    spec = importlib.util.spec_from_file_location("run_eval", RUN_EVAL)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_eval_scores_everything_and_nothing_extra():
    report = load_eval().evaluate(TestClient(create_app()))  # conftest gives a fresh database
    assert report.failures == 0, "\n".join(report.lines)
    assert report.passes == 17 + 3 + 1 + 1  # facts + flags + findings + never-extracted


def test_eval_notices_a_wrong_value():
    """The eval itself is checked: claim the PDF NAV is the spreadsheet's figure, and it must fail."""
    run_eval = load_eval()
    expected = run_eval.load_expected()
    [pdf_nav] = [f for f in expected["facts"]
                 if (f["document"], f["metric"], f["entity_level"]) == ("pdf", "nav", "partner")]
    pdf_nav["amount"] = "3401000"
    report = run_eval.evaluate(TestClient(create_app()), expected)
    assert report.failures == 1
    assert any(line.startswith("  WRONG pdf  partner nav") for line in report.lines)
