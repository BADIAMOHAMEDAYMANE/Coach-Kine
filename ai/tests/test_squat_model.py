"""Tests du modèle branché dans le module squat (ai/exercises/squat.py, M2.13).

Le modèle est un petit Random Forest entraîné à la volée (tables fabriquées de test_squat_train, ou REHAB26 sans
une personne) : aucun téléchargement depuis MLflow ou DagsHub pendant les tests.
"""

import numpy as np
import pandas as pd
import pytest

from ai.exercises import squat
from ai.exercises.squat import CLASSES, CORRECT, LATERAL_CODES, MODEL_FEATURES, analyze_squat
from ai.tests.test_squat_counting import squat_video
from ai.tests.test_squat_features import DATASETS, HAS_REHAB26, rotate
from ai.tests.test_squat_train import fake_table
from ai.training.squat import train
from coach_contracts.conventions import RepLabel

FPS = 30.0


class FixedModel:
    """Faux classifieur scikit-learn : mêmes probabilités pour chaque répétition, colonnes vues retenues."""

    def __init__(self, probabilities: dict[str, float], features=MODEL_FEATURES):
        self.classes_ = np.array(list(probabilities))
        self.feature_names_in_ = np.array(list(features))
        self._row = np.array(list(probabilities.values()))
        self.seen_columns: list[str] = []

    def predict_proba(self, rows: pd.DataFrame) -> np.ndarray:
        self.seen_columns = list(rows.columns)
        return np.tile(self._row, (len(rows), 1))


def three_squats():
    return squat_video([60, 150, 240])


@pytest.fixture(scope="module")
def small_forest():
    train.N_TREES, trees = 20, train.N_TREES
    try:
        model, _ = train.fit_final(fake_table(), grid={"min_samples_leaf": (1,), "max_features": ("sqrt",)})
    finally:
        train.N_TREES = trees
    return model


def test_counting_is_the_same_with_or_without_a_model(small_forest):
    world, image = three_squats()
    without, with_model = analyze_squat(world, image, FPS), analyze_squat(world, image, FPS, model=small_forest)
    assert [(r.index, r.start_s, r.end_s, r.key_angle_deg) for r in without] == [
        (r.index, r.start_s, r.end_s, r.key_angle_deg) for r in with_model
    ]
    assert len(with_model) == 3
    assert all(set(r.errors) <= set(CLASSES) - {CORRECT} for r in with_model)
    assert all((r.label == RepLabel.INCORRECT) == bool(r.errors) for r in with_model)


def test_the_label_comes_from_the_model():
    world, image = three_squats()
    sure_error = FixedModel({CORRECT: 0.05, "SHALLOW_SQUAT": 0.7, "KNEES_INSIDE": 0.25})
    assert all(
        r.errors == ["SHALLOW_SQUAT"] and r.label == RepLabel.INCORRECT
        for r in analyze_squat(world, image, FPS, model=sure_error)
    )
    sure_correct = FixedModel({CORRECT: 0.8, "SHALLOW_SQUAT": 0.2})
    assert all(
        r.errors == [] and r.label == RepLabel.CORRECT for r in analyze_squat(world, image, FPS, model=sure_correct)
    )


def test_an_error_is_announced_only_when_p_correct_falls_below_the_threshold(monkeypatch):
    world, image = three_squats()
    unsure = FixedModel({CORRECT: 0.3, "LIFTED_HEELS": 0.45, "KNEES_FORWARD": 0.25})
    assert squat.DECISION_RULE == "p_correct" and squat.CONFIDENCE_THRESHOLD < 0.3
    assert all(r.errors == [] and r.label == RepLabel.CORRECT for r in analyze_squat(world, image, FPS, model=unsure))
    monkeypatch.setattr(squat, "CONFIDENCE_THRESHOLD", 0.5)  # le seuil se règle en changeant une seule valeur
    assert all(r.errors == ["LIFTED_HEELS"] for r in analyze_squat(world, image, FPS, model=unsure))
    probabilities = pd.DataFrame([[0.3, 0, 0, 0.25, 0.45, 0]], columns=list(CLASSES))
    assert list(squat.classify(probabilities, 0.3)) == [CORRECT]  # P(correct) = seuil : pas d'erreur annoncée
    assert list(squat.classify(probabilities, 0.31)) == ["LIFTED_HEELS"]  # l'erreur la plus probable
    # Même si CORRECT reste la classe la plus probable, une erreur est annoncée sous le seuil
    likely_correct = pd.DataFrame([[0.4, 0.35, 0.25, 0, 0, 0]], columns=list(CLASSES))
    assert list(squat.classify(likely_correct, 0.5)) == ["SHALLOW_SQUAT"]


def test_the_module_uses_the_threshold_carried_by_the_model(monkeypatch):
    world, image = three_squats()
    unsure = FixedModel({CORRECT: 0.3, "LIFTED_HEELS": 0.45, "KNEES_FORWARD": 0.25})
    assert squat.model_threshold(unsure) == squat.CONFIDENCE_THRESHOLD  # modèle sans seuil (v1) : seuil de secours
    setattr(unsure, squat.THRESHOLD_ATTRIBUTE, 0.5)  # seuil posé par train.py
    assert squat.model_threshold(unsure) == 0.5
    assert all(r.errors == ["LIFTED_HEELS"] for r in analyze_squat(world, image, FPS, model=unsure))
    monkeypatch.setattr(squat, "CONFIDENCE_THRESHOLD", 0.9)  # le seuil du modèle passe avant celui du module
    setattr(unsure, squat.THRESHOLD_ATTRIBUTE, 0.2)
    assert all(r.errors == [] for r in analyze_squat(world, image, FPS, model=unsure))
    for wrong in (1.0, -0.1):  # hors de [0, 1), comme pour le bras : refusé
        setattr(unsure, squat.THRESHOLD_ATTRIBUTE, wrong)
        with pytest.raises(ValueError, match="hors de"):
            squat.model_threshold(unsure)


def test_lateral_errors_are_never_announced_in_profile():
    world, image = three_squats()
    lateral = FixedModel({CORRECT: 0.05, "KNEES_INSIDE": 0.6, "SHALLOW_SQUAT": 0.35})
    front = analyze_squat(world, image, FPS, model=lateral)
    profile = analyze_squat(rotate(world, 90), image, FPS, model=lateral)
    assert all(r.errors == ["KNEES_INSIDE"] for r in front)
    assert all(r.errors == ["SHALLOW_SQUAT"] for r in profile)  # genoux rentrés invisibles de profil
    assert not any(set(r.errors) & set(LATERAL_CODES) for r in profile)


def test_features_are_passed_in_the_order_the_model_learned():
    world, image = three_squats()
    order = list(reversed(MODEL_FEATURES))
    model = FixedModel({CORRECT: 1.0}, features=order)
    analyze_squat(world, image, FPS, model=model)
    assert model.seen_columns == order


def test_no_repetition_means_no_call_to_the_model():
    world, image = squat_video([])  # personne debout, immobile

    class Forbidden(FixedModel):
        def predict_proba(self, rows):
            raise AssertionError("modèle appelé sans répétition")

    assert analyze_squat(world, image, FPS, model=Forbidden({CORRECT: 1.0})) == []


def test_training_and_module_share_the_same_decision():
    probabilities = pd.DataFrame([[0.2, 0.5, 0.3, 0, 0, 0], [0.6, 0.4, 0, 0, 0, 0]], columns=list(CLASSES))
    assert (
        list(train.with_threshold(probabilities, 0.5))
        == list(squat.classify(probabilities, 0.5))
        == ["SHALLOW_SQUAT", CORRECT]
    )


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_module_labels_match_the_model_on_an_unseen_person():
    from ai.core.toolkit import load_rehab26
    from ai.training.squat.dataset import feature_table

    table = feature_table(DATASETS)
    person = sorted(table["person"].unique())[0]
    model = (
        train.make_model(min_samples_leaf=1, max_features="sqrt")
        .set_params(n_estimators=50)
        .fit(table.loc[table["person"] != person, list(MODEL_FEATURES)], table.loc[table["person"] != person, "type"])
    )
    worlds, reps = load_rehab26("squat", DATASETS, space="world")
    images, _ = load_rehab26("squat", DATASETS, space="image")
    seq = int(reps.loc[reps["person"] == person, "seq"].iloc[0])
    block = reps[(reps["seq"] == seq) & (reps["view"] == reps.loc[reps["seq"] == seq, "view"].iloc[0])]
    first, last = max(int(block["start"].min()) - 45, 0), int(block["end"].max()) + 45  # un bloc, comme une vidéo
    world, image = worlds[seq][first : last + 1], images[seq][first : last + 1]

    without = analyze_squat(world, image, FPS)
    with_model = analyze_squat(world, image, FPS, model=model)
    assert [(r.start_s, r.end_s) for r in with_model] == [(r.start_s, r.end_s) for r in without]
    assert abs(len(with_model) - len(block)) <= 1  # comptage de M2.8 : ± 1 répétition
    bounds, summaries, profile = squat.repetition_summaries(world, image, FPS)
    expected = squat.classify(squat.model_probabilities(model, summaries, profile), squat.model_threshold(model))
    assert [r.errors for r in with_model] == [[] if e == CORRECT else [e] for e in expected]
