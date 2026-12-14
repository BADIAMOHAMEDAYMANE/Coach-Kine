"""Crée un compte avec mot de passe, ou change le mot de passe d'un compte existant (tâche M4.14).

En ligne (DEMO_MODE=0), c'est le seul moyen d'avoir des comptes qui peuvent se connecter : l'API ne crée de compte avec
mot de passe qu'en mode démo (comptes publics de seed.json), et un patient ajouté par son kiné (POST /kine/patients)
n'a pas de mot de passe utilisable.

Sur la VM, depuis /opt/coach-kine, précédé de « docker compose -f infra/docker-compose.prod.yml exec backend » :
    python -m app.create_user kine@exemple.fr --role kine --name "Prénom Nom"    # nouveau compte
    python -m app.create_user patient@exemple.fr    # compte existant : nouveau mot de passe
En local, depuis backend/ : python -m app.create_user … (lit le .env du dépôt, comme app.check_connections).

Le mot de passe est saisi deux fois, sans affichage. Il n'y a pas d'option --password : un mot de passe passé en
argument resterait dans l'historique du terminal et serait visible dans la liste des processus.
"""

import argparse
import re
import sys
from getpass import getpass

from dotenv import load_dotenv

from app.auth import MAX_PASSWORD_BYTES, hash_password
from app.config import ConfigError, Settings
from app.db import create_db_engine
from app.models import User, create_tables
from app.repository import Repository, open_repository
from app.seed import SEED_FILE
from coach_contracts.api import EMAIL_PATTERN
from coach_contracts.conventions import Role
from coach_contracts.seed import SeedData

MIN_PASSWORD_LENGTH = 12
MAX_EMAIL_LENGTH = 320  # tailles des colonnes de la table users (app/models.py)
MAX_NAME_LENGTH = 200


class CommandError(Exception):
    """Demande impossible : le message est affiché tel quel et rien n'est changé en base."""


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    load_dotenv()
    try:
        settings = Settings.from_env()
    except ConfigError as exc:
        print(f"Configuration KO : {exc}", file=sys.stderr)
        return 1

    engine = create_db_engine(settings.database_url)
    try:
        email = _check_email(args.email)
        create_tables(engine)  # base neuve (API pas encore démarrée) : les mêmes tables que celles de l'API
        with open_repository(engine) as repo:
            print(_create_or_update(repo, email, args))
        return 0
    except CommandError as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):  # Ctrl+C ou Ctrl+D pendant la saisie du mot de passe
        print("\nAnnulé : aucun changement.", file=sys.stderr)
        return 1
    finally:
        engine.dispose()


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m app.create_user",
        description="Crée un compte avec mot de passe, ou change le mot de passe d'un compte existant. "
        "Le mot de passe est demandé deux fois, sans affichage.",
    )
    parser.add_argument("email", help="e-mail du compte (identifiant de connexion)")
    parser.add_argument("--role", choices=[role.value for role in Role], help="rôle, pour un nouveau compte")
    parser.add_argument("--name", help="nom complet entre guillemets, pour un nouveau compte")
    return parser


def _create_or_update(repo: Repository, email: str, args: argparse.Namespace) -> str:
    user = repo.get_user_by_email(email)
    if user is None:
        if args.role is None or args.name is None:
            raise CommandError(f"aucun compte {email} : pour le créer, indiquer --role et --name")
        name = _check_name(args.name)
        password_hash = hash_password(_ask_password())
        user = repo.add_user(email=email, full_name=name, role=Role(args.role), password_hash=password_hash)
        message = f"Compte créé : {email} ({user.role.value})"
    else:
        _check_unchanged(user, args)
        user.password_hash = hash_password(_ask_password())
        message = f"Mot de passe changé : {email} ({user.role.value})"
    repo.commit()
    return message + "".join(f"\nÀ noter : {note}" for note in _notes(repo, user))


def _check_email(raw: str) -> str:
    email = raw.strip().lower()
    if len(email) > MAX_EMAIL_LENGTH or not re.fullmatch(EMAIL_PATTERN, email):
        raise CommandError(f"adresse e-mail invalide : {raw!r}")
    return email


def _check_name(raw: str) -> str:
    name = raw.strip()
    if not name or len(name) > MAX_NAME_LENGTH:
        raise CommandError(f"--name doit faire de 1 à {MAX_NAME_LENGTH} caractères")
    return name


def _check_unchanged(user: User, args: argparse.Namespace) -> None:
    """Compte existant : seul le mot de passe change (rôle et nom : gestion des comptes par l'admin, M4.17)."""
    if args.role is not None and Role(args.role) != user.role:
        raise CommandError(f"{user.email} est déjà un compte {user.role.value} : cette commande ne change pas le rôle")
    if args.name is not None and args.name.strip() != user.full_name:
        raise CommandError(
            f"{user.email} existe déjà sous le nom « {user.full_name} » : cette commande ne change pas le nom"
        )


def _ask_password() -> str:
    password = getpass(f"Mot de passe ({MIN_PASSWORD_LENGTH} caractères au moins, rien ne s'affiche) : ")
    _check_password(password)
    if getpass("Le même mot de passe, une seconde fois : ") != password:
        raise CommandError("les deux saisies diffèrent")
    return password


def _check_password(password: str) -> None:
    if len(password) < MIN_PASSWORD_LENGTH:
        raise CommandError(f"mot de passe trop court ({MIN_PASSWORD_LENGTH} caractères au moins)")
    if len(password.encode()) > MAX_PASSWORD_BYTES:
        raise CommandError(f"mot de passe trop long ({MAX_PASSWORD_BYTES} octets au plus)")
    if password in _public_passwords():
        raise CommandError("mot de passe public (comptes de démo de seed.json) : en choisir un autre")


def _public_passwords() -> set[str]:
    seed = SeedData.model_validate_json(SEED_FILE.read_text(encoding="utf-8"))
    return {user.password for user in seed.users}


def _notes(repo: Repository, user: User) -> list[str]:
    notes = []
    if not user.active:
        notes.append("compte désactivé, il ne pourra pas se connecter")
    if user.role == Role.PATIENT and repo.kine_of(user.id) is None:
        notes.append("patient sans kiné : son kiné l'ajoute avec cet e-mail, puis lui prescrit un programme")
    return notes


if __name__ == "__main__":
    sys.exit(main())
