"""M4.24 : GET /metrics pour Prometheus (décision 0016) ; requêtes et analyses comptées."""

import json
import sys
from pathlib import Path

import pytest
from app.main import create_app
from app.metrics import ApiMetrics, analysis_source
from fastapi.testclient import TestClient
from prometheus_client.parser import text_string_to_metric_families

from coach_contracts.analysis import AnalysisFailure, AnalysisResult, FailureCode
from coach_contracts.conventions import Exercise, Role, Status

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"


def example(name: str) -> AnalysisResult:
    return AnalysisResult.model_validate(json.loads((EXAMPLES / name).read_text(encoding="utf-8")))


def failing_result(exercise: Exercise) -> AnalysisResult:
    return AnalysisResult(
        exercise=exercise,
        status=Status.FAILED,
        fps=30,
        duration_s=12.0,
        repetitions=0,
        correct=0,
        failure=AnalysisFailure(code=FailureCode.NO_PERSON_DETECTED, detail="Aucune personne détectée."),
    )


def upload(client: TestClient, headers: dict[str, str], content: bytes, exercise: str = "squat") -> None:
    files = {"file": ("video.mp4", content, "video/mp4")}
    response = client.post("/videos", files=files, data={"exercise": exercise}, headers=headers)
    assert response.status_code == 201, response.text


def samples(client: TestClient) -> dict[tuple[str, frozenset], float]:
    """Valeurs exposées par /metrics : {(nom, étiquettes): valeur}."""
    response = client.get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    return {
        (sample.name, frozenset(sample.labels.items())): sample.value
        for family in text_string_to_metric_families(response.text)
        for sample in family.samples
    }


def value(client: TestClient, name: str, **labels: str) -> float:
    return samples(client).get((name, frozenset(labels.items())), 0.0)


# ---------------------------------------------------------------- Route et requêtes
def test_metrics_are_exposed_but_not_part_of_the_c2_contract(client):
    names = {name for name, _ in samples(client)}
    assert "python_info" in names
    if sys.platform.startswith("linux"):  # ProcessCollector lit /proc : Linux seulement (image Docker, CI)
        assert "process_resident_memory_bytes" in names
    assert "/metrics" not in client.get("/openapi.json").json()["paths"]


def test_requests_are_counted_by_route_and_status_group(client, accounts):
    headers = accounts.headers(accounts.create(Role.PATIENT))
    for _ in range(2):
        assert client.get("/videos", headers=headers).status_code == 200
    assert client.get("/videos").status_code == 401

    assert value(client, "http_requests_total", method="GET", handler="/videos", status="2xx") == 2
    assert value(client, "http_requests_total", method="GET", handler="/videos", status="4xx") == 1
    count = value(client, "http_request_duration_seconds_count", method="GET", handler="/videos")
    assert count == 3


def test_probes_and_unknown_addresses_are_not_counted(client):
    assert client.get("/health").status_code == 200
    assert client.get("/wp-login.php").status_code == 404
    client.get("/metrics")
    handlers = {dict(labels).get("handler") for name, labels in samples(client) if name == "http_requests_total"}
    assert handlers.isdisjoint({"/health", "/metrics", "/wp-login.php", "none"})


def test_each_app_has_its_own_registry(settings):
    # Les tests créent une application par test : le registre global refuserait les mêmes métriques deux fois
    with TestClient(create_app(settings)) as first, TestClient(create_app(settings)) as second:
        assert first.app.state.metrics.registry is not second.app.state.metrics.registry
        assert first.get("/me").status_code == 401
        assert value(first, "http_requests_total", method="GET", handler="/me", status="4xx") == 1
        assert value(second, "http_requests_total", method="GET", handler="/me", status="4xx") == 0


# ---------------------------------------------------------------- Analyses
def test_analysis_by_the_model_is_counted_with_its_duration(client, accounts, mp4):
    # Stub (AI_MODE=stub) : l'exemple du contrat C4 porte un model_version, il compte comme « model »
    upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(14.0))

    assert value(client, "coach_analyses_total", exercise="squat", status="done", source="model") == 1
    assert value(client, "coach_analysis_duration_seconds_count", exercise="squat") == 1


def test_analysis_by_the_rules_is_counted_apart(start_api, mp4):
    # model_version vide : le modèle n'a pas pu être chargé, analyze() est retombée sur les règles (alerte M1.33)
    by_rules = example("analysis_result_done.json").model_copy(update={"model_version": None})
    with start_api(lambda path, exercise: by_rules) as (client, accounts):
        upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(14.0))
        assert value(client, "coach_analyses_total", exercise="squat", status="done", source="rules") == 1
        assert value(client, "coach_analyses_total", exercise="squat", status="done", source="model") == 0


@pytest.mark.parametrize(
    "analyzer",
    [
        pytest.param(lambda path, exercise: failing_result(exercise), id="échec rendu par l'IA"),
        pytest.param(lambda path, exercise: 1 / 0, id="IA qui plante"),
    ],
)
def test_failed_analyses_are_counted(start_api, mp4, analyzer):
    with start_api(analyzer) as (client, accounts):
        upload(client, accounts.headers(accounts.create(Role.PATIENT)), mp4(12.0), exercise="arm_abduction")
        assert value(client, "coach_analyses_total", exercise="arm_abduction", status="failed", source="none") == 1
        assert value(client, "coach_analysis_duration_seconds_count", exercise="arm_abduction") == 1


def test_analysis_source():
    done = example("analysis_result_done.json")
    assert analysis_source(done) == "model"
    assert analysis_source(done.model_copy(update={"model_version": None})) == "rules"
    assert analysis_source(failing_result(Exercise.SQUAT)) == "none"


def test_record_analysis_without_an_app():
    metrics = ApiMetrics()
    metrics.record_analysis(example("analysis_result_done_arm_abduction.json"), 2.5)
    labels = {"exercise": "arm_abduction", "status": "done", "source": "model"}
    assert metrics.registry.get_sample_value("coach_analyses_total", labels) == 1
    duration = metrics.registry.get_sample_value("coach_analysis_duration_seconds_sum", {"exercise": "arm_abduction"})
    assert duration == 2.5
