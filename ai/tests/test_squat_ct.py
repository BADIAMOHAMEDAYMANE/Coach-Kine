"""Tests de l'entraînement continu du squat : retrain.py (déclencheur, chaîne complète), synthetic.py et l'essai à
blanc de la porte (promotion.promote, dry_run).

Données fabriquées (synthetic.py), base MLflow temporaire : rien ne part sur DagsHub.
"""

import subprocess

import pytest

from ai.tests.test_squat_train import ONE
from ai.training.squat import candidates, promotion, retrain, synthetic, tracking, train
from ai.training.squat.retrain import Champion, Trigger, code_changes, decide, dry_run_required, is_local_store
from coach_contracts.mlflow_conventions import PRODUCTION_ALIAS

pytestmark = pytest.mark.filterwarnings("ignore::DeprecationWarning")  # avertissement interne de MLflow (SQLAlchemy)

COMMIT = "abc1234def5678"


@pytest.fixture(autouse=True)
def quick(monkeypatch):
    """20 arbres et un seul réglage : même code, tests rapides."""
    monkeypatch.setattr(train, "N_TREES", 20)
    monkeypatch.setattr(train, "PARAM_GRID", ONE)
    one_point = {
        name: candidates.Candidate(
            c.name, c.model_type, c.factory, c.grid and {k: v[:1] for k, v in c.grid.items()}, c.publishable
        )
        for name, c in candidates.candidates().items()
    }
    monkeypatch.setattr(retrain, "candidates", lambda: one_point)


@pytest.fixture
def store(tmp_path, monkeypatch):
    """Base MLflow temporaire désignée par l'environnement ; commit Git fixe sur chaque essai."""
    mlflow = pytest.importorskip("mlflow")
    uri = "sqlite:///" + (tmp_path / "mlflow.db").as_posix()
    monkeypatch.setenv("MLFLOW_TRACKING_URI", uri)
    monkeypatch.delenv(retrain.SUMMARY_ENV, raising=False)
    monkeypatch.setattr(tracking, "git_state", lambda repo=None: {"git_commit": COMMIT, "git_dirty": "false"})
    return mlflow.MlflowClient(tracking_uri=uri)


def test_local_and_remote_registries():
    assert is_local_store("sqlite:///C:/x/mlflow.db") and is_local_store("mlruns") and is_local_store("file:///x")
    assert not is_local_store("https://dagshub.com/equipe/coach-kine.mlflow")


def test_a_remote_registry_only_gets_a_dry_run_unless_the_team_allows_it(monkeypatch):
    remote = "https://dagshub.com/equipe/coach-kine.mlflow"
    monkeypatch.delenv(retrain.REMOTE_PROMOTION_ENV, raising=False)
    assert dry_run_required(remote) and not dry_run_required("sqlite:///x.db")
    assert dry_run_required("sqlite:///x.db", requested=True)
    monkeypatch.setenv(retrain.REMOTE_PROMOTION_ENV, "true")
    assert not dry_run_required(remote)


def test_the_trigger_retrains_only_when_it_cannot_prove_nothing_changed(monkeypatch):
    assert decide(Champion()).run  # premier modèle
    champion = Champion("1", "run", COMMIT)
    assert decide(champion, always=True).run
    assert decide(Champion("1", "run", None)).run  # commit inconnu
    assert decide(Champion("1", "run", COMMIT, dirty=True)).run  # changements non commités
    monkeypatch.setattr(retrain, "code_changes", lambda since, repo=None: None)
    assert "absent" in decide(champion).reason
    monkeypatch.setattr(retrain, "code_changes", lambda since, repo=None: [])
    assert (
        decide(champion) == Trigger(False, decide(champion).reason) and "rien à réentraîner" in decide(champion).reason
    )
    monkeypatch.setattr(retrain, "code_changes", lambda since, repo=None: ["ai/exercises/squat.py"])
    trigger = decide(champion)
    assert trigger.run and trigger.changed == ["ai/exercises/squat.py"]


def test_code_changes_lists_modified_and_new_files_of_the_model_code(tmp_path):
    def git(*args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
            cwd=tmp_path,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()

    git("init", "-q")
    (tmp_path / "ai" / "training" / "squat").mkdir(parents=True)
    (tmp_path / "ai" / "exercises").mkdir()
    (tmp_path / "ai" / "exercises" / "squat.py").write_text("SEUIL = 1\n")
    (tmp_path / "README.md").write_text("doc\n")
    git("add", ".")
    git("commit", "-q", "-m", "champion")
    commit = git("rev-parse", "HEAD")
    assert code_changes(commit, tmp_path) == []
    (tmp_path / "README.md").write_text("autre doc\n")  # hors du code du modèle
    assert code_changes(commit, tmp_path) == []
    (tmp_path / "ai" / "exercises" / "squat.py").write_text("SEUIL = 2\n")
    (tmp_path / "ai" / "training" / "squat" / "nouveau.py").write_text("x = 1\n")
    assert code_changes(commit, tmp_path) == ["ai/exercises/squat.py", "ai/training/squat/nouveau.py"]
    assert code_changes("0" * 40, tmp_path) is None  # commit absent de l'historique


def test_synthetic_data_has_the_columns_of_the_feature_table():
    table = synthetic.synthetic_table(per_class=2)
    assert set(train.PROBABILITY_KEYS) | {"type", "errors", "view_angle", *train.MODEL_FEATURES} <= set(table.columns)
    assert sorted(table["person"].unique()) == list(synthetic.PEOPLE)
    assert table.equals(synthetic.synthetic_table(per_class=2))  # même graine, mêmes répétitions
    assert {"f1_macro", "false_alarms"} <= set(synthetic.synthetic_rules(table))


def test_a_dry_run_of_the_gate_moves_no_alias(store):
    table, calibration = synthetic.synthetic_table(per_class=3), synthetic.synthetic_calibration()
    candidate = retrain.candidates()["random_forest"]
    rules, counting = synthetic.synthetic_rules(table), {"rep_count_mae": 0.0}
    first = train.train_on(table, rules, counting, candidate, publish=True, calibration=calibration)
    assert first.promoted and first.version == "squat-classifier@1"
    second = train.train_on(table, rules, counting, candidate, publish=True, dry_run=True, calibration=calibration)
    assert not second.promoted and second.dry_run and second.decision in ("accepted", "refused")
    version = store.get_model_version(promotion.NAME, "2")
    assert version.tags["gate_mode"] == "dry_run" and version.tags["gate"] == second.decision
    assert str(store.get_model_version_by_alias(promotion.NAME, PRODUCTION_ALIAS).version) == "1"
    assert set(store.get_registered_model(promotion.NAME).aliases) == {PRODUCTION_ALIAS}  # ni challenger ni previous


def test_the_chain_trains_only_when_the_model_code_changed(store, tmp_path, monkeypatch):
    path = tmp_path / "ct.md"
    assert retrain.main(["--synthetic", "--report", str(path)]) == 0  # aucun champion : premier modèle
    assert str(store.get_model_version_by_alias(promotion.NAME, PRODUCTION_ALIAS).version) == "1"
    run = store.get_run(store.get_model_version(promotion.NAME, "1").run_id)
    assert run.data.tags["ct_data"] == "synthetic" and run.data.tags["ct_mode"] == "live"
    assert "premier modèle" in path.read_text(encoding="utf-8")

    monkeypatch.setattr(retrain, "code_changes", lambda since, repo=None: [])  # rien n'a changé depuis COMMIT
    assert retrain.main(["--synthetic", "--report", str(path)]) == 0
    assert len(store.search_model_versions(f"name='{promotion.NAME}'")) == 1  # pas de nouvelle version
    assert "rien à réentraîner" in path.read_text(encoding="utf-8")

    monkeypatch.setattr(retrain, "code_changes", lambda since, repo=None: ["ai/exercises/squat.py"])
    assert retrain.main(["--synthetic", "--report", str(path)]) == 0  # code modifié : challenger, porte
    version = store.get_model_version(promotion.NAME, "2")
    assert version.tags["gate"] in ("accepted", "refused") and version.tags["gate_mode"] == "live"
    text = path.read_text(encoding="utf-8")
    assert "ai/exercises/squat.py" in text and "| metrics |" in text and "**Décision**" in text


def test_synthetic_data_never_goes_to_a_remote_registry(monkeypatch):
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "https://dagshub.com/equipe/coach-kine.mlflow")
    with pytest.raises(SystemExit):
        retrain.main(["--synthetic"])
