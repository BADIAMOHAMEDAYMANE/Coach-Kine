#!/usr/bin/env bash
# Restauration d'une sauvegarde (propriétaire : M1, M1.11) : base, et vidéos si un dossier est donné.
#
# Sur la VM : sudo /opt/coach-kine/infra/vm/restore.sh <fichier.dump> [dossier des vidéos]
#   <fichier.dump>        sauvegarde de backup.sh (coach-AAAAMMJJ-HHMMSS.dump)
#   [dossier des vidéos]  copie du volume « videos » faite par pull-backup.sh (dossier videos/)
#
# ATTENTION : les tables de la base sont remplacées par celles de la sauvegarde. L'API est arrêtée pendant la
# restauration, puis relancée. Les vidéos sont ajoutées au volume (un fichier de même nom est remplacé).
# --yes en premier argument évite la question de confirmation.
#
# Variables : REPO_DIR, COMPOSE_FILE, ENV_FILE, COMPOSE_PROJECT_NAME (comme backup.sh).
set -euo pipefail

assume_yes=0
if [[ "${1:-}" = "--yes" ]]; then
	assume_yes=1
	shift
fi
dump="${1:?Usage : restore.sh [--yes] <fichier.dump> [dossier des vidéos]}"
videos="${2:-}"

REPO_DIR="${REPO_DIR:-/opt/coach-kine}"
COMPOSE_FILE="${COMPOSE_FILE:-$REPO_DIR/infra/docker-compose.prod.yml}"
ENV_FILE="${ENV_FILE:-$REPO_DIR/.env}"

compose() { docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" "$@"; }

[[ -f "$dump" ]] || { echo "Sauvegarde introuvable : $dump" >&2; exit 1; }
if [[ -n "$videos" ]] && [[ ! -d "$videos" ]]; then
	echo "Dossier des vidéos introuvable : $videos" >&2
	exit 1
fi

# Lire la sauvegarde avant de toucher à quoi que ce soit.
tables="$(compose exec -T postgres pg_restore --list < "$dump" | grep -c ' TABLE DATA ' || true)"
if [[ "${tables:-0}" -eq 0 ]]; then
	echo "Échec : $dump n'est pas une sauvegarde lisible (aucune table)" >&2
	exit 1
fi

echo "Sauvegarde : $dump ($tables tables)"
if [[ -n "$videos" ]]; then
	echo "Vidéos     : $videos ($(find "$videos" -type f | wc -l | tr -d ' ') fichiers)"
fi
if [[ "$assume_yes" -ne 1 ]]; then
	printf "Les tables actuelles de la base seront remplacées. Continuer ? [o/N] "
	read -r answer
	case "$answer" in
		o | O | oui | OUI) ;;
		*) echo "Annulé."; exit 1 ;;
	esac
fi

# L'API s'arrête pour qu'aucune écriture n'ait lieu pendant la restauration ; relancée même en cas d'échec.
compose stop backend
trap 'compose start backend >/dev/null' EXIT

# Une seule transaction : en cas d'erreur, la base reste telle qu'elle était. --no-owner : le propriétaire des
# tables est l'utilisateur de cette VM, même si la sauvegarde vient d'une VM dont POSTGRES_USER était différent.
compose exec -T postgres sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges --single-transaction' < "$dump"
echo "Base restaurée."

if [[ -n "$videos" ]]; then
	# Copie par un conteneur jetable de l'image du backend (utilisateur coach, propriétaire des vidéos), monté sur
	# le volume « videos » (API arrêtée). Archive sans attributs étendus ni fichiers ._* quand elle part d'un Mac.
	COPYFILE_DISABLE=1 tar --no-xattrs -C "$videos" -cf - . |
		compose run --rm --no-deps -T --entrypoint tar backend -C /storage --no-same-owner -xf -
	echo "Vidéos restaurées."
fi

compose start backend
trap - EXIT
echo "API relancée : vérifier avec  docker compose -f $COMPOSE_FILE --env-file $ENV_FILE ps"
