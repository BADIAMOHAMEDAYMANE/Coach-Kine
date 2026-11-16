"""Chargement des données de démonstration (contrat C7, tâche M4.7), seulement si DEMO_MODE=1.

Ajoute les comptes, liens et programmes de contracts/examples/seed.json qui manquent ; ne modifie ni ne
supprime jamais ce qui existe. On peut donc redémarrer le serveur autant de fois qu'on veut.
"""

from pathlib import Path

import coach_contracts
from app.auth import hash_password
from app.repository import Repository
from coach_contracts.seed import SeedData

SEED_FILE = Path(coach_contracts.__file__).resolve().parents[1] / "examples" / "seed.json"


def load_demo_seed(repo: Repository, path: Path = SEED_FILE) -> int:
    """Charge les données de démo absentes ; renvoie le nombre de comptes ajoutés."""
    seed = SeedData.model_validate_json(path.read_text(encoding="utf-8"))

    added = 0
    for user in seed.users:
        if repo.get_user(user.id) is None and repo.get_user_by_email(user.email) is None:
            repo.add_user(
                user_id=user.id,
                email=user.email,
                full_name=user.full_name,
                role=user.role,
                password_hash=hash_password(user.password),
            )
            added += 1

    for link in seed.links:
        both_exist = repo.get_user(link.patient_id) and repo.get_user(link.kine_id)
        if both_exist and repo.kine_of(link.patient_id) is None:
            repo.link_patient(link.patient_id, link.kine_id)

    for program in seed.programs:
        if repo.get_user(program.patient_id) and repo.get_program(program.patient_id) is None:
            repo.set_program(program.patient_id, program.items)

    repo.commit()
    return added
