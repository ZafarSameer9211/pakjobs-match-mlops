from app.matcher import extract_skills
from app.state import read_state
from mlops.evaluate import gate, load_golden
from mlops.release import promote, rollback
from monitoring.analyze import analyze, p95, psi


def test_golden_set_size():
    assert len(load_golden()) >= 20


def test_java_is_not_javascript():
    assert extract_skills("JavaScript engineer", True) == {"javascript"}


def test_good_candidate_passes():
    assert gate("1.1.0")["passed"]


def test_bad_candidate_is_blocked():
    assert promote("1.1.0")
    assert not promote("1.2.0")
    assert read_state()["current"] == "1.1.0"


def test_rollback_restores_known_good():
    promote("1.1.0")
    promote("1.2.0", drill=True)
    assert rollback() == "1.1.0"
    assert read_state()["current"] == "1.1.0"


def test_p95_and_drift():
    assert p95(list(range(1, 101))) == 95
    assert psi([5, 7, 10, 15], [5, 7, 10, 15]) == 0
    assert psi([5, 7, 10, 15], [40] * 4) > 0.2


def test_error_alert():
    base = {"path": "/v1/match", "latency_ms": 5, "model_version": "1.1.0"}
    records = [{**base, "status": 500}] + [{**base, "status": 200, "label": "no_match", "input_words": 7}] * 9
    assert any("error_rate" in a for a in analyze(records)["alerts"])
