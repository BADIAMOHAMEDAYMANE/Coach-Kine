"""Tests du modèle branché dans le module du bras (ai/exercises/arm_abduction.py, M3.12).

Le modèle est un faux classifieur (probabilités fixées) ou un petit Random Forest entraîné à la volée (table
fabriquée de test_arm_model, ou REHAB26 sans une personne) : aucun accès à MLflow ni à DagsHub pendant les tests.
"""

import numpy as np
import pandas as pd
import pytest

from ai.exercises import arm_abduction as arm
from ai.exercises.arm_abduction import CLASSES, CORRECT, MODEL_FEATURES, SIDE_CODES, analyze_arm_abduction
from ai.tests.test_arm_counting import DATASETS, HAS_REHAB26, lifts
from ai.tests.test_arm_features import image_of, pose, turn
from ai.tests.test_arm_model import synthetic_table
from ai.training.arm_abduction import model as training
from coach_contracts.conventions import RepLabel

FPS = 30.0


class FixedModel:
    """Faux classifieur scikit-learn : mêmes probabilités pour chaque répétition ; retient les colonnes reçues."""

    def __init__(self, probabilities: dict[str, float], features=MODEL_FEATURES):
        self.classes_ = np.array(list(probabilities))
        self.feature_names_in_ = np.array(list(features))
        self._row = np.array(list(probabilities.values()))
        self.seen_columns: list[str] = []

    def predict_proba(self, rows: pd.DataFrame) -> np.ndarray:
        self.seen_columns = list(rows.columns)
        return np.tile(self._row, (len(rows), 1))


def three_lifts(peak: float = 150.0) -> tuple[np.ndarray, np.ndarray]:
    """Points « world » et « image » d'une vidéo de trois levées du bras jusqu'à `peak` degrés, filmée de face."""
    angle, _ = lifts([peak] * 3)
    world = np.concatenate([pose(abduction=a) for a in angle])
    return world, image_of(world)


def errors_with(model, world: np.ndarray, image: np.ndarray) -> list[list[str]]:
    reps = analyze_arm_abduction(world, image, FPS, model=model)
    assert len(reps) == 3 and all((r.label == RepLabel.INCORRECT) == bool(r.errors) for r in reps)
    return [r.errors for r in reps]


@pytest.fixture(scope="module")
def small_forest():
    table = synthetic_table(per_type=4)
    return training.make_model(n_trees=20).fit(table[MODEL_FEATURES], table["type"])


def test_counting_is_the_same_with_or_without_a_model(small_forest):
    world, image = three_lifts()
    without = analyze_arm_abduction(world, image, FPS)
    with_model = analyze_arm_abduction(world, image, FPS, model=small_forest)
    assert [(r.index, r.start_s, r.end_s, r.key_angle_deg) for r in without] == \
           [(r.index, r.start_s, r.end_s, r.key_angle_deg) for r in with_model]
    assert len(with_model) == 3 and all(set(r.errors) <= set(CLASSES) - {CORRECT} for r in with_model)


def test_the_label_comes_from_the_model_not_from_the_rules():
    world, image = three_lifts(peak=100.0)  # sommets sous le seuil : les règles annoncent LOW_ABDUCTION
    assert [r.errors for r in analyze_arm_abduction(world, image, FPS)] == [["LOW_ABDUCTION"]] * 3
    sure_error = FixedModel({CORRECT: 0.1, "BENT_ARM": 0.7, "ARM_FORWARD": 0.2})
    assert errors_with(sure_error, world, image) == [["BENT_ARM"]] * 3
    sure_correct = FixedModel({CORRECT: 0.8, "LOW_ABDUCTION": 0.2})
    assert errors_with(sure_correct, world, image) == [[]] * 3


def test_the_confidence_threshold_holds_back_unsure_errors(monkeypatch):
    world, image = three_lifts()
    unsure = FixedModel({CORRECT: 0.3, "ARM_FORWARD": 0.45, "BENT_ARM": 0.25})
    assert errors_with(unsure, world, image) == [["ARM_FORWARD"]] * 3  # seuil 0 : classe la plus probable
    monkeypatch.setattr(arm, "CONFIDENCE_THRESHOLD", 0.5)  # le seuil se règle en changeant une seule valeur
    assert errors_with(unsure, world, image) == [[]] * 3
    probabilities = pd.DataFrame([[0.3, 0.0, 0.45, 0.25, 0.0, 0.0], [0.5, 0.5, 0.0, 0.0, 0.0, 0.0]],
                                 columns=list(CLASSES))
    assert list(arm.classify(probabilities, 0.4)) == ["ARM_FORWARD", CORRECT]  # égalité avec CORRECT : rien
    assert list(arm.classify(probabilities, 0.5)) == [CORRECT, CORRECT]  # 0,45 < 0,5 : pas d'erreur annoncée


def test_a_threshold_stored_with_the_model_wins_over_the_module_one(monkeypatch):
    world, image = three_lifts()
    unsure = FixedModel({CORRECT: 0.3, "ARM_FORWARD": 0.45, "BENT_ARM": 0.25})
    setattr(unsure, arm.THRESHOLD_ATTRIBUTE, 0.5)  # seuil rangé avec le modèle (M3.15, fiche 0015)
    assert errors_with(unsure, world, image) == [[]] * 3
    monkeypatch.setattr(arm, "CONFIDENCE_THRESHOLD", 0.9)  # celui du module ne sert qu'aux modèles sans seuil
    setattr(unsure, arm.THRESHOLD_ATTRIBUTE, 0.0)
    assert errors_with(unsure, world, image) == [["ARM_FORWARD"]] * 3
    assert arm.model_threshold(FixedModel({CORRECT: 1.0})) is None  # version 1 : pas de seuil rangé
    for wrong in (1.0, -0.1, "0,5"):
        setattr(unsure, arm.THRESHOLD_ATTRIBUTE, wrong)
        with pytest.raises(ValueError):
            arm.model_threshold(unsure)


def test_side_errors_are_never_announced_in_profile():
    world, image = three_lifts()
    side = FixedModel({CORRECT: 0.2, "HEAD_TO_SIDE": 0.5, "LOW_ABDUCTION": 0.3})
    profile = turn(world, 90.0)
    assert errors_with(side, world, image) == [["HEAD_TO_SIDE"]] * 3
    assert errors_with(side, profile, image_of(profile)) == [["LOW_ABDUCTION"]] * 3  # tête invisible de profil
    assert set(SIDE_CODES) == {"ELEVATED_SHOULDER", "HEAD_TO_SIDE"}


def test_features_are_passed_in_the_order_the_model_learned():
    world, image = three_lifts()
    order = list(reversed(MODEL_FEATURES))
    model = FixedModel({CORRECT: 1.0}, features=order)
    errors_with(model, world, image)
    assert model.seen_columns == order


def test_no_repetition_means_no_call_to_the_model():
    world = np.concatenate([pose()] * 90)  # bras le long du corps, immobile

    class Forbidden(FixedModel):
        def predict_proba(self, rows):
            raise AssertionError("modèle appelé sans répétition")

    assert analyze_arm_abduction(world, image_of(world), FPS, model=Forbidden({CORRECT: 1.0})) == []


def test_with_threshold_zero_the_module_announces_the_class_measured_in_m310():
    rng = np.random.default_rng(0)
    probabilities = pd.DataFrame(rng.dirichlet(np.ones(len(CLASSES)), size=200), columns=list(CLASSES))
    assert list(arm.classify(probabilities, 0.0)) == list(probabilities.idxmax(axis=1))  # predict() de M3.10


@pytest.mark.skipif(not HAS_REHAB26, reason="jeu REHAB26 absent")
def test_rehab26_module_labels_match_the_model_on_an_unseen_person():
    from ai.core.toolkit import load_rehab26
    from ai.training.arm_abduction.dataset import feature_table

    table = feature_table(DATASETS)
    person = sorted(table["person"].unique())[0]
    seen = table[table["person"] != person]
    model = training.make_model({"min_samples_leaf": 3, "max_features": 0.5}, n_trees=50)
    model.fit(seen[MODEL_FEATURES], seen["type"])
    worlds, reps = load_rehab26("arm_abduction", DATASETS, space="world")
    images, _ = load_rehab26("arm_abduction", DATASETS, space="image")
    seq = int(reps.loc[reps["person"] == person, "seq"].iloc[0])
    block = reps[(reps["seq"] == seq) & (reps["view"] == reps.loc[reps["seq"] == seq, "view"].iloc[0])]
    first, last = max(int(block["start"].min()) - 45, 0), int(block["end"].max()) + 45  # un bloc, comme une vidéo
    world, image = worlds[seq][first:last + 1], images[seq][first:last + 1]

    without = analyze_arm_abduction(world, image, FPS)
    with_model = analyze_arm_abduction(world, image, FPS, model=model)
    assert [(r.start_s, r.end_s) for r in with_model] == [(r.start_s, r.end_s) for r in without]
    assert abs(len(with_model) - len(block)) <= 1  # comptage de M3.8 : ± 1 répétition
    _, inputs, view = arm.repetition_summaries(world, image, FPS)
    expected = arm.classify(arm.model_probabilities(model, inputs, abs(view) > arm.PROFILE_VIEW_DEG))
    assert [r.errors for r in with_model] == [[] if label == CORRECT else [label] for label in expected]
