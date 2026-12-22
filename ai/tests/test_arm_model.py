"""Tests des modèles du bras (ai/training/arm_abduction/model.py : Random Forest de M3.10, candidats de M3.15).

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
from ai.exercises.arm_abduction import (
    CLASSES,
    MODEL_FEATURES,
    RULES,
    SIDE_CODES,
    SUMMARY_COLUMNS,
    THRESHOLD_ATTRIBUTE,
    model_threshold,
    repetition_summaries,
)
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
                rows.append(
                    {
                        "person": f"p{k + 1}",
                        "type": kind,
                        "errors": [kind] if kind_index else [],
                        "view_angle_signed": 30.0 if j % 2 else 80.0,
                        **dict(zip(MODEL_FEATURES, values, strict=True)),
                    }
                )
    table = pd.DataFrame(rows)
    table.loc[table.index[::7], MODEL_FEATURES[-2]] = np.nan
    return table


@pytest.fixture
def few_trees(monkeypatch):
    """Forêts de 25 arbres pour les données fabriquées : mêmes conclusions, tests rapides."""
    monkeypatch.setattr(m, "N_TREES", 25)
    monkeypatch.setattr(m, "SELECTION_TREES", 25)


@pytest.fixture
def few_iterations(monkeypatch):
    """Gradient boosting de 20 itérations pour les données fabriquées : tests rapides."""
    monkeypatch.setattr(m, "GB_SETTINGS", m.GB_SETTINGS | {"max_iter": 20, "min_samples_leaf": 5})


@pytest.fixture
def fake_video(monkeypatch):
    """Toute vidéo lue dure 10 s à 30 images/s et donne le squelette factice (AI_POSE=fake)."""
    frames = round(SECONDS * FPS)
    monkeypatch.setattr(
        analysis, "read_video_info", lambda path: VideoInfo(fps=FPS, frame_count=frames, duration_s=frames / FPS)
    )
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

    def spy(train, test, params, n_trees=None, candidate=m.DEFAULT_CANDIDATE):
        calls.append((set(train["person"]), set(test["person"])))
        return real(train, test, params, n_trees, candidate)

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


def test_each_person_gets_probabilities_from_a_model_trained_without_them(monkeypatch, few_trees):
    table = synthetic_table(per_type=4)
    table.loc[table.index[::3], "view_angle_estimated"] = 80.0  # un tiers filmé de profil (angle estimé)
    _, chosen = m.cross_validated_types(table, SMALL_GRID)
    real, fits = m.make_model, []

    def spy(params=None, n_trees=None):
        model = real(params, n_trees)
        fit = model.fit

        def recorded(inputs, types):
            fits.append((set(table.loc[inputs.index, "person"]), model.min_samples_leaf))
            return fit(inputs, types)

        model.fit = recorded
        return model

    monkeypatch.setattr(m, "make_model", spy)
    probabilities = m.person_out_probabilities(table, chosen)
    people, leaf = set(table["person"]), dict(zip(chosen["person"], chosen["min_samples_leaf"], strict=True))
    judged = [(people - trained).pop() for trained, _ in fits]
    assert all(len(people - trained) == 1 for trained, _ in fits)  # chaque modèle : tout le monde sauf une personne
    assert sorted(judged) == sorted(people)  # chaque personne jugée une fois
    assert [leaf[person] for person in judged] == [used for _, used in fits]  # avec les réglages retenus pour elle
    assert list(probabilities.columns) == list(CLASSES) and probabilities.notna().all().all()
    profile = table["view_angle_estimated"] > 60
    assert np.allclose(probabilities.loc[profile, list(SIDE_CODES)], 0.0)  # de profil, comme dans le module
    assert np.allclose(probabilities[~profile].sum(axis=1), 1.0)


def test_settings_that_do_not_follow_the_split_are_refused(few_trees):
    table = synthetic_table(per_type=2)
    _, chosen = m.cross_validated_types(table, SMALL_GRID[:1])
    with pytest.raises(ValueError, match="autre découpage"):
        m.person_out_probabilities(table, chosen.iloc[::-1])
    with pytest.raises(ValueError, match="découpages"):
        m.person_out_probabilities(table, chosen.iloc[1:])


def test_a_higher_threshold_trades_found_errors_for_fewer_false_alarms():
    table = synthetic_table(per_type=2)
    probabilities = pd.DataFrame(0.05, index=table.index, columns=list(CLASSES))
    for row, kind in table["type"].items():
        if kind == "CORRECT":  # fausse alerte au seuil 0 : LOW_ABDUCTION à 0,45, devant CORRECT à 0,35
            probabilities.loc[row, ["CORRECT", "LOW_ABDUCTION"]] = [0.35, 0.45]
        else:  # erreur annoncée tant que le seuil reste sous 0,55
            probabilities.loc[row, ["CORRECT", kind]] = [0.25, 0.55]
    tradeoff = m.threshold_tradeoff(table, probabilities, (0.0, 0.5, 0.6))
    assert tradeoff.index.tolist() == pytest.approx([0.0, 0.5, 0.6])
    assert list(tradeoff.columns) == list(m.TRADEOFF_MEASURES)
    assert tradeoff["recall_incorrect"].tolist() == pytest.approx([1.0, 1.0, 0.0])
    assert tradeoff["false_alarms"].tolist() == pytest.approx([1.0, 0.0, 0.0])
    # seuil 0 : LOW_ABDUCTION à moitié juste (les répétitions correctes en plus), les quatre autres codes justes
    assert tradeoff["f1_macro"].tolist() == pytest.approx([0.933, 1.0, 0.0], abs=0.001)


def test_the_highest_threshold_keeps_every_expected_error_announced():
    repetitions = pd.DataFrame(
        {
            "attendu": ["LOW_ABDUCTION"] * 3 + ["CORRECT"],
            "modèle": ["LOW_ABDUCTION", "LOW_ABDUCTION", "CORRECT", "CORRECT"],
            "P(attendu)": [0.62, 0.48, 0.2, 0.1],
        }
    )
    assert m.highest_threshold(repetitions) == pytest.approx(0.48)  # 0,2 : déjà manquée ; CORRECT : sans objet
    assert m.highest_threshold(repetitions.iloc[3:]) == pytest.approx(1.0)
    assert m.highest_threshold(pd.DataFrame()) == pytest.approx(1.0)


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
    assert run.data.tags["task"] == "M3.15" and run.data.tags["candidate"] == "random_forest"
    assert run.data.params["confidence_threshold"] == "0.0" and run.data.metrics["model_size_mb"] > 0
    people = pd.read_csv(mlflow.artifacts.download_artifacts(f"runs:/{run.info.run_id}/per_person.csv"), index_col=0)
    assert sorted(people.index) == ["p1", "p2", "p3", "p4", "p5"] and "f1_macro" in people.columns  # pour la porte
    with pytest.raises(ValueError, match="recall_incorrect"):
        mlflow_metrics({"f1_macro": 1.0}, rep_count_mae=0.0)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_each_publication_is_a_new_challenger_and_never_the_production(command_line, tmp_path, capsys):
    import mlflow

    for _ in range(2):
        assert m.main([str(tmp_path), "--publish"]) == 0
    name, client = REGISTERED_MODEL[Exercise.ARM_ABDUCTION], mlflow.MlflowClient()
    assert len(client.search_model_versions(f"name='{name}'")) == 2  # une version de plus à chaque publication
    aliases = {alias: str(version) for alias, version in client.get_registered_model(name).aliases.items()}
    assert aliases == {m.CHALLENGER_ALIAS: "2"} and PRODUCTION_ALIAS not in aliases  # seule la porte décide (M3.15)
    out = capsys.readouterr().out
    assert f"Modèle publié : {model_version_string(Exercise.ARM_ABDUCTION, 2)} (alias challenger)" in out
    assert "ai.training.arm_abduction.promotion 2" in out  # la commande de la porte est donnée
    challenger = mlflow.sklearn.load_model(f"models:/{name}@{m.CHALLENGER_ALIAS}")
    final, _ = m.fit_final(command_line)
    rows = command_line[MODEL_FEATURES]
    assert list(challenger.predict(rows)) == list(final.predict(rows))
    assert model_threshold(challenger) == pytest.approx(0.0)  # Random Forest : seuil du module, rangé avec lui


def test_calibration_shows_the_threshold_tradeoff_then_each_repetition(command_line, tmp_path, capsys, monkeypatch):
    videos = pd.DataFrame(
        [
            {
                "vidéo": "bras/calibration/p1/pexels_1.mp4",
                "attendu": "1 × LOW_ABDUCTION",
                "comptées": 1,
                "prédit": "LOW_ABDUCTION ×1",
            }
        ]
    )
    repetitions = pd.DataFrame(
        [
            {
                "vidéo": "pexels_1.mp4",
                "rép.": 1,
                "attendu": "LOW_ABDUCTION",
                "angle max (°)": 110.0,
                "marge LOW_ABDUCTION (°)": 5.149,
                "P(CORRECT)": 0.2,
                "P(attendu)": 0.7,
                "modèle": "LOW_ABDUCTION",
                "règles": "LOW_ABDUCTION",
            }
        ]
    )
    monkeypatch.setattr(m, "calibration_check", lambda model: (videos, repetitions))
    assert m.main([str(tmp_path), "--calibration"]) == 0
    out = capsys.readouterr().out
    tradeoff = out.split("Seuil de confiance du module sur REHAB26")[1].split("Vidéos de calibration")[0]
    assert all(name in tradeoff for name in m.TRADEOFF_MEASURES)
    assert "Répétitions des vidéos de calibration" in out and "5.15" in out  # marge de la répétition, au centième
    assert "reste sous 0.70" in out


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
    videos, repetitions = m.calibration_check(AlwaysLow(), tmp_path, write_truth(tmp_path, GOOD_ROWS))
    assert read == ["pexels_1000001.mp4", "pexels_1000002.mp4"]  # GOOD_ROWS[2] est une vidéo de test : jamais lue
    assert videos["comptées"].tolist() == [3, 3] and set(videos["prédit"]) == {"LOW_ABDUCTION ×3"}
    assert repetitions["vidéo"].tolist() == ["pexels_1000001.mp4"] * 3 + ["pexels_1000002.mp4"] * 3
    assert repetitions["rép."].tolist() == [1, 2, 3] * 2 and set(repetitions["modèle"]) == {"LOW_ABDUCTION"}
    assert repetitions["attendu"].tolist() == ["CORRECT"] * 3 + ["LOW_ABDUCTION"] * 3  # vérité terrain de chaque vidéo
    assert repetitions["P(attendu)"].tolist() == pytest.approx([0.0] * 3 + [1.0] * 3)
    assert repetitions["P(CORRECT)"].tolist() == pytest.approx([0.0] * 6)
    margin = RULES["LOW_ABDUCTION"][2] - repetitions["angle max (°)"]
    assert repetitions["marge LOW_ABDUCTION (°)"].tolist() == pytest.approx(margin.tolist())
    assert ((margin > 0) == repetitions["règles"].str.contains("LOW_ABDUCTION")).all()  # règle ⇔ marge positive
    assert m.highest_threshold(repetitions) == pytest.approx(1.0)  # seule la seconde vidéo attend une erreur


def test_the_gradient_boosting_candidate_has_its_own_settings():
    model = m.make_model({"learning_rate": 0.1, "max_leaf_nodes": 7}, n_trees=5, candidate="gradient_boosting")
    assert type(model).__name__ == "HistGradientBoostingClassifier"
    assert (model.learning_rate, model.max_leaf_nodes, model.max_iter) == (0.1, 7, m.GB_SETTINGS["max_iter"])
    assert model.class_weight == "balanced" and model.early_stopping is False  # résultat reproductible
    assert m.default_grid("gradient_boosting") == m.GB_GRID and m.default_grid() == m.PARAM_GRID
    with pytest.raises(ValueError, match="candidat inconnu"):
        m.make_model(candidate="xgboost")


def fixed_probabilities(table: pd.DataFrame, correct: dict[str, float], error: float) -> pd.DataFrame:
    """Probabilités fabriquées : `correct` pour les répétitions correctes, `error` pour le bon code des autres."""
    probabilities = pd.DataFrame(0.0, index=table.index, columns=list(CLASSES))
    for row, kind in table["type"].items():
        if kind == "CORRECT":
            probabilities.loc[row, list(correct)] = list(correct.values())
        else:
            probabilities.loc[row, ["CORRECT", kind]] = [1.0 - error, error]
    return probabilities


def test_the_threshold_is_the_best_f1_under_the_false_alarm_ceiling(monkeypatch):
    table = synthetic_table(per_type=2)
    reference = fixed_probabilities(table, {"CORRECT": 0.9, "LOW_ABDUCTION": 0.1}, 0.6)  # aucune fausse alerte
    candidate = fixed_probabilities(table, {"CORRECT": 0.35, "LOW_ABDUCTION": 0.45}, 0.55)
    seen = []

    def person_out(judged, factory):
        seen.append(set(judged["person"]))
        return candidate if type(factory()).__name__ == "HistGradientBoostingClassifier" else reference

    monkeypatch.setattr(m, "_person_out_probabilities", person_out)
    # sous 0,45 : chaque correcte devient une fausse alerte ; à 0,55 et au-delà : plus aucune erreur annoncée
    assert m.choose_threshold(table, {"learning_rate": 0.1}) == pytest.approx(0.45)  # le plus petit des meilleurs
    assert seen == [set(table["person"])] * 2  # sur les seules personnes reçues
    always_wrong = fixed_probabilities(table, {"CORRECT": 0.05, "LOW_ABDUCTION": 0.95}, 0.55)
    monkeypatch.setattr(
        m,
        "_person_out_probabilities",
        lambda judged, factory: always_wrong if type(factory()).__name__.startswith("Hist") else reference,
    )
    assert m.choose_threshold(table, {}) == pytest.approx(0.0)  # rien sous le plafond : le moins de fausses alertes
    hesitant = fixed_probabilities(table, {"CORRECT": 0.35, "LOW_ABDUCTION": 0.45}, 0.42)
    hesitant.loc[table["type"] != "CORRECT", "CORRECT"] = 0.3  # erreurs à peine sûres : annoncées sous 0,42
    monkeypatch.setattr(
        m,
        "_person_out_probabilities",
        lambda judged, factory: hesitant if type(factory()).__name__.startswith("Hist") else reference,
    )
    # sans plafond, le meilleur F1 serait sous 0,42 : toutes les erreurs, mais chaque correcte en fausse alerte
    assert m.choose_threshold(table, {}) == pytest.approx(0.45)


def test_each_person_gets_a_threshold_chosen_without_them(monkeypatch, few_iterations):
    table = synthetic_table(per_type=3)
    table.loc[table.index[::4], "view_angle_estimated"] = 80.0  # des vues de profil
    judged_without = []

    def threshold(train, params):
        judged_without.append(set(table["person"]) - set(train["person"]))
        return 0.25

    monkeypatch.setattr(m, "choose_threshold", threshold)
    predicted, chosen, probabilities = m.candidate_evaluation(table, "gradient_boosting", m.GB_GRID[:1])
    assert [len(missing) for missing in judged_without] == [1] * 5  # toujours sans la personne jugée
    assert sorted(person for missing in judged_without for person in missing) == sorted(chosen["person"])
    assert chosen["threshold"].tolist() == [0.25] * 5 and predicted.notna().all()
    profile = table["view_angle_estimated"] > 60
    assert np.allclose(probabilities.loc[profile, list(SIDE_CODES)], 0.0)  # comme le module
    scores = evaluate(table, predicted)
    assert scores["f1_macro"] > 0.9 and scores["false_alarms"] < 0.1  # erreurs séparables
    people = m.per_person_scores(table, predicted)
    assert list(people.index) == ["p1", "p2", "p3", "p4", "p5"]
    assert list(people.columns) == ["f1_macro", "recall_incorrect", "false_alarms"]


def test_the_delivered_model_carries_its_threshold(monkeypatch, few_trees, few_iterations):
    table = synthetic_table(per_type=3)
    monkeypatch.setattr(m, "choose_threshold", lambda train, params: 0.3)
    boosted, params = m.fit_final(table, m.GB_GRID[:1], "gradient_boosting")
    assert params == m.GB_GRID[0] and getattr(boosted, THRESHOLD_ATTRIBUTE) == pytest.approx(0.3)
    forest, _ = m.fit_final(table, SMALL_GRID[:1])
    assert model_threshold(forest) == pytest.approx(m.CONFIDENCE_THRESHOLD)  # Random Forest : seuil du module


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_a_gradient_boosting_run_keeps_its_threshold_through_mlflow(tmp_path, monkeypatch, few_iterations):
    import mlflow

    table = synthetic_table(per_type=3)
    monkeypatch.setattr(m, "choose_threshold", lambda train, params: 0.2)
    model, params = m.fit_final(table, m.GB_GRID[:1], "gradient_boosting")
    uri = "sqlite:///" + (tmp_path / "mlflow.db").as_posix()
    people = m.per_person_scores(table, table["type"])
    logged = m.log_run(
        evaluate(table, table["type"]),
        0.0,
        model,
        params,
        pd.DataFrame([params]),
        len(table),
        tracking_uri=uri,
        candidate="gradient_boosting",
        people=people,
    )
    run = mlflow.MlflowClient(tracking_uri=uri).get_run(logged.run_id)
    assert run.info.run_name == "gradient-boosting" and run.data.tags["candidate"] == "gradient_boosting"
    assert run.data.tags["model_type"] == "HistGradientBoostingClassifier"
    assert run.data.params["confidence_threshold"] == "0.2" and run.data.params["max_iter"] == "20"
    loaded = mlflow.sklearn.load_model(f"runs:/{logged.run_id}/model")  # format skops, comme analyze()
    assert model_threshold(loaded) == pytest.approx(0.2)  # le seuil voyage avec le modèle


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
