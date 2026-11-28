"""Réglages communs aux tests du bloc IA.

Aucun test ne lit un serveur MLflow par hasard : MLFLOW_TRACKING_URI est retirée de l'environnement de chaque test.
Une session où elle est restée (après une publication, par exemple) donnerait sinon à analyze() un vrai modèle et
changerait ses étiquettes. Un test qui a besoin d'un serveur la remet lui-même (monkeypatch.setenv).
"""

import pytest


@pytest.fixture(autouse=True)
def no_mlflow_server(monkeypatch):
    monkeypatch.delenv("MLFLOW_TRACKING_URI", raising=False)
