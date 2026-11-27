"""Tests du Random Forest du bras (ai/training/arm_abduction/model.py, M3.10).

Sans REHAB26 : une table fabriquée où chaque erreur déplace sa propre variable, et le squelette factice de M3.5
(AI_POSE=fake) pour une vidéo. Le test REHAB26 vérifie que le modèle fait mieux que les règles de M3.8, chaque
personne étant jugée par un modèle entraîné sans elle.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from ai.core import analyze as analysis
from ai.core.analyze import POSE_ENV, VideoInfo, fake_extract, fake_repetitions
from ai.exercises.arm_abduction import CLASSES, MODEL_FEATURES, RULES, SUMMARY_COLUMNS, repetition_summaries
from ai.training.arm_abduction import model as m
from ai.training.arm_abduction.model import as_errors, evaluate, mlflow_metrics
from coach_contracts.conventions import Exercise
from coach_contracts.mlflow_conventions import (
    EXPERIMENT,
    PRODUCTION_ALIAS,
    REGISTERED_MODEL,
    REQUIRED_METRICS,
    SPLIT_TAG_VALUE,
    model_version_string,
)

REPO = Path(__file__).resolve().parents[2]
DATASETS = Path(os.environ.get("KINE_DATASETS", REPO.parent / "datasets"))
HAS_REHAB26 = (DATASETS / "rehab26" / "Segmentation.csv").exists()
FPS, SECONDS = 30.0, 10.0
SMALL_GRID = ({"min_samples_leaf": 2, "max_features": "sqrt"}, {"min_samples_leaf": 3, "max_features": 0.5})


def synthetic_table(per_type: int = 10, people: int = 5, seed: int = 0) -> pd.DataFrame:
    """Répétitions fabriquées : chaque erreur déplace sa propre variable, chaque personne a son propre décalage, des
    valeurs manquent (comme dans REHAB26) ; la moitié est filmée de biais (30°), l'autre de profil (80°)."""
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(people):
        offset = rng.normal(0.0, 0.2)
        for kind_index, kind in enumerate(CLASSES):
            for j in range(per_type):
                values = rng.normal(offset, 0.3, len(MODEL_FEATURES))
                if kind_index:
                    values[kind_index] += 3.0
                rows.append({"person": f"p{k + 1}", "type": kind, "errors": [kind] if kind_index else [],
                             "view_angle_signed": 30.0 if j % 2 else 80.0,
                             **dict(zip(MODEL_FEATURES, values, strict=True))})
    table = pd.DataFrame(rows)
    table.loc[table.index[::7], MODEL_FEATURES[-2]] = np.nan
    return table


@pytest.fixture
def few_trees(monkeypatch):
    """Forêts de 25 arbres pour les données fabriquées : mêmes conclusions, tests rapides."""
    monkeypatch.setattr(m, "N_TREES", 25)
    monkeypatch.setattr(m, "SELECTION_TREES", 25)


@pytest.fixture
def fake_video(monkeypatch):
    """Toute vidéo lue dure 10 s à 30 images/s et donne le squelette factice (AI_POSE=fake)."""
    frames = round(SECONDS * FPS)
    monkeypatch.setattr(analysis, "read_video_info", lambda path: VideoInfo(fps=FPS, frame_count=frames,
                                                                             duration_s=frames / FPS))
    monkeypatch.setenv(POSE_ENV, "fake")


def test_model_reads_the_repetition_summary_and_the_view_of_the_video():
    assert MODEL_FEATURES == [*SUMMARY_COLUMNS, "view_angle_estimated"]
    assert {"shoulder_tilt_max", "head_offset_delta"} <= set(MODEL_FEATURES)  # variables ajoutées en M3.10
    assert CLASSES == ("CORRECT", *RULES)


def test_a_video_gives_one_row_of_inputs_per_counted_repetition(fake_video):
    points = fake_extract("video.mp4")
    bounds, inputs, view = repetition_summaries(points["world"], points["image"], FPS)
    assert list(inputs.columns) == MODEL_FEATURES and len(inputs) == len(bounds) == fake_repetitions(SECONDS)
    assert abs(view) < 1.0  # squelette factice filmé de face
    assert inputs["view_angle_estimated"].to_numpy() == pytest.approx(view)  # même angle pour toute la vidéo
    assert inputs["arm_trunk_angle_peak"].to_numpy() == pytest.approx(160.0, abs=1.0)


def test_types_become_the_errors_of_each_repetition():
    assert as_errors(pd.Series(["CORRECT", "BENT_ARM"])).tolist() == [[], ["BENT_ARM"]]


def test_each_person_is_judged_by_a_model_trained_without_them(monkeypatch, few_trees):
    table, calls = synthetic_table(per_type=4), []
    real = m._fit_predict

    def spy(train, test, params, n_trees=None):
        calls.append((set(train["person"]), set(test["person"])))
        return real(train, test, params, n_trees)

    monkeypatch.setattr(m, "_fit_predict", spy)
    predicted, chosen = m.cross_validated_types(table, SMALL_GRID)
    assert all(not (trained & judged) for trained, judged in calls)  # jamais la même personne des deux côtés
    assert len(calls) == 5 * (4 * len(SMALL_GRID) + 1)  # réglages choisis sur 4 personnes, puis un modèle par personne
    assert sorted(chosen["person"]) == ["p1", "p2", "p3", "p4", "p5"] and predicted.notna().all()
    assert all({key: row[key] for key in SMALL_GRID[0]} in SMALL_GRID for row in chosen.to_dict("records"))


def test_separable_errors_are_found(few_trees):
    table = synthetic_table(per_type=6)
    scores = evaluate(table, m.cross_validated_types(table, SMALL_GRID)[0])
    assert scores["f1_macro"] > 0.9 and scores["recall_incorrect"] > 0.9 and scores["false_alarms"] < 0.1


def test_the_setting_with_the_best_f1_is_chosen(few_trees):
    stumps, full = {"max_depth": 1, "max_features": "sqrt"}, {"min_samples_leaf": 1, "max_features": "sqrt"}
    assert m.choose_params(synthetic_table(per_type=6), (stumps, full)) == full  # un seul nœud : six cas impossibles


def test_framing_scores_keep_only_the_advised_camera_angles():
    table = synthetic_table(per_type=4)
    predicted = table["type"].where(table["view_angle_signed"] < 45, "CORRECT")  # juste de biais, faux de profil
    scores = evaluate(table, predicted)
    assert scores["framing_f1_macro"] == pytest.approx(1.0) and scores["f1_macro"] < 1.0


def test_final_model_is_trained_on_everyone_with_the_chosen_setting(few_trees):
    table = synthetic_table(per_type=4)
    model, params = m.fit_final(table, SMALL_GRID)
    assert params in SMALL_GRID and set(model.classes_) == set(CLASSES) and model.n_estimators == m.N_TREES
    assert {key: getattr(model, key) for key in params} == params  # le modèle livré a bien les réglages choisis
    assert list(model.feature_names_in_) == MODEL_FEATURES


@pytest.fixture
def command_line(tmp_path, monkeypatch, few_trees):
    """La commande sur une table fabriquée (REHAB26 absent), avec un seul réglage et une base MLflow temporaire."""
    pytest.importorskip("mlflow")
    monkeypatch.setenv("MLFLOW_TRACKING_URI", "sqlite:///" + (tmp_path / "mlflow.db").as_posix())
    table = synthetic_table(per_type=4)
    monkeypatch.setattr(m, "feature_table", lambda datasets: table)
    monkeypatch.setattr(m, "counting_mae", lambda datasets: 0.014)
    monkeypatch.setattr(m, "PARAM_GRID", SMALL_GRID[1:])  # un seul réglage : la commande va plus vite
    monkeypatch.setattr(m, "rules_leave_one_person_out", lambda t: as_errors(t["type"]))  # pas de variables M3.7
    return table


@pytest.mark.filterwarnings("ignore::DeprecationWarning")  # avertissement interne de MLflow (SQLAlchemy)
def test_command_line_compares_with_the_rules_and_logs_a_c8_run(command_line, tmp_path, capsys):
    import mlflow

    store = mlflow.MlflowClient(tracking_uri=os.environ["MLFLOW_TRACKING_URI"])  # base désignée par l'environnement
    assert m.main([str(tmp_path), "--mlflow"]) == 0
    out = capsys.readouterr().out
    assert "règles (M3.8)" in out and "Random Forest" in out and "Modèle final" in out
    run = store.get_run(out.split("Essai MLflow :")[1].split()[0])
    assert mlflow.get_experiment(run.info.experiment_id).name == EXPERIMENT[Exercise.ARM_ABDUCTION]
    assert run.data.tags["owner"] == "M3" and run.data.tags["split"] == SPLIT_TAG_VALUE
    assert run.data.tags["dataset"] == m.DATASET and run.data.params["min_samples_leaf"] == "3"
    for name in (*REQUIRED_METRICS, *(f"f1_{code}" for code in RULES)):
        assert name in run.data.metrics, name
    assert run.data.metrics["rep_count_mae"] == pytest.approx(0.014) and run.data.metrics["f1_macro"] > 0.9
    assert {"python_version", "numpy_version", "pandas_version", "sklearn_version"} <= set(run.data.tags)
    assert run.info.artifact_uri.startswith((tmp_path / "artifacts").as_uri())  # à côté de la base, hors du dépôt
    client = mlflow.MlflowClient()
    assert "reglages_par_personne.csv" in [item.path for item in client.list_artifacts(run.info.run_id)]
    loaded = mlflow.sklearn.load_model(f"runs:/{run.info.run_id}/model")  # modèle livré, relu depuis MLflow
    assert list(loaded.feature_names_in_) == MODEL_FEATURES and loaded.n_estimators == m.N_TREES
    assert client.search_registered_models() == []  # --mlflow seul : rien n'est publié
    with pytest.raises(ValueError, match="recall_incorrect"):
        mlflow_metrics({"f1_macro": 1.0}, rep_count_mae=0.0)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_each_publication_is_a_new_version_with_the_production_alias(command_line, tmp_path, capsys):
    import mlflow

    for _ in range(2):
        assert m.main([str(tmp_path), "--publish"]) == 0
    name, client = REGISTERED_MODEL[Exercise.ARM_ABDUCTION], mlflow.MlflowClient()
    assert len(client.search_model_versions(f"name='{name}'")) == 2  # une version de plus à chaque publication
    assert int(client.get_model_version_by_alias(name, PRODUCTION_ALIAS).version) == 2  # alias sur la dernière
    assert f"Modèle publié : {model_version_string(Exercise.ARM_ABDUCTION, 2)}" in capsys.readouterr().out
    production = mlflow.sklearn.load_model(f"models:/{name}@{PRODUCTION_ALIAS}")  # ce que chargera analyze()
    final, _ = m.fit_final(command_line)
    rows = command_line[MODEL_FEATURES]
    assert list(production.predict(rows)) == list(final.predict(rows))


def test_calibration_check_never_reads_a_test_video(fake_video, tmp_path, monkeypatch):
    from ai.tests.test_real_videos import GOOD_ROWS, write_truth

    read = []
    real_extractor = analysis.pose_extractor()

    def extractor(path):
        read.append(Path(path).name)
        return real_extractor(path)

    class AlwaysLow:  # modèle sûr que chaque répétition est « bras pas assez haut »
        classes_ = np.array(CLASSES)

        def predict_proba(self, inputs):
            return np.tile([float(kind == "LOW_ABDUCTION") for kind in CLASSES], (len(inputs), 1))

    monkeypatch.setattr(analysis, "pose_extractor", lambda: extractor)
    result = m.calibration_check(AlwaysLow(), tmp_path, write_truth(tmp_path, GOOD_ROWS))
    assert read == ["pexels_1000001.mp4", "pexels_1000002.mp4"]  # GOOD_ROWS[2] est une vidéo de test : jamais lue
    assert result["comptées"].tolist() == [3, 3] and set(result["prédit"]) == {"LOW_ABDUCTION ×3"}


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_model_does_better_than_the_rules():
    from ai.training.arm_abduction.dataset import feature_table

    table = feature_table(DATASETS)
    scores = evaluate(table, m.person_out_types(table, {"min_samples_leaf": 3, "max_features": "sqrt"}))
    rules = m.rules_baseline(table)
    assert scores["f1_macro"] > rules["f1_macro"] + 0.08  # mesuré : 0,44 contre 0,31
    assert scores["framing_f1_macro"] > rules["framing_f1_macro"] + 0.08  # mesuré : 0,53 contre 0,41
    assert scores["recall_incorrect"] > rules["recall_incorrect"] + 0.15  # mesuré : 0,69 contre 0,43
    assert (table["view_angle_estimated"] - table["view_angle_signed"]).abs().median() < 8  # mesuré : 6,5°
