#!/usr/bin/env bash
# Sauvegarde de la base de la VM (propriétaire : M1, M1.11) : pg_dump au format « custom », vérifié, rotation.
#
# Sur la VM : sudo /opt/coach-kine/infra/vm/backup.sh
# Lancé chaque jour par coach-kine-backup.timer, et par pull-backup.sh (poste de M1) avant la copie hors de la VM.
# Les vidéos ne sont pas recopiées ici (le disque de 30 Go ne peut pas les garder deux fois) : pull-backup.sh les
# synchronise directement depuis le volume « videos ».
#
# Variables (valeurs par défaut = la VM) : REPO_DIR, COMPOSE_FILE, ENV_FILE, BACKUP_DIR, KEEP (sauvegardes gardées).
# COMPOSE_PROJECT_NAME, s'il est défini, remplace le nom « coach-kine » du Compose (tests sur un autre projet).
set -euo pipefail

REPO_DIR="${REPO_DIR:-/opt/coach-kine}"
COMPOSE_FILE="${COMPOSE_FILE:-$REPO_DIR/infra/docker-compose.prod.yml}"
ENV_FILE="${ENV_FILE:-$REPO_DIR/.env}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/coach-kine}"
KEEP="${KEEP:-7}"

# Sans < /dev/null, « exec -T » lit l'entrée standard (clavier, session SSH) et peut avaler la suite d'un script.
compose() { docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" "$@"; }

# Au démarrage de la VM, le minuteur peut passer avant que PostgreSQL soit prêt : attendre jusqu'à 5 min.
ready=0
for _ in $(seq 1 30); do
	if compose exec -T postgres sh -c 'pg_isready -q -U "$POSTGRES_USER" -d "$POSTGRES_DB"' </dev/null 2>/dev/null; then
		ready=1
		break
	fi
	sleep 10
done
if [[ "$ready" -ne 1 ]]; then
	echo "Échec : PostgreSQL ne répond pas (docker compose ps pour voir l'état des services)" >&2
	exit 1
fi

umask 077
mkdir -p "$BACKUP_DIR/db"
stamp="$(date -u +%Y%m%d-%H%M%S)"
part="$BACKUP_DIR/db/.coach-$stamp.dump.part"
out="$BACKUP_DIR/db/coach-$stamp.dump"
trap 'rm -f "$part"' EXIT

# pg_dump dans le conteneur, avec ses propres variables POSTGRES_* : aucun mot de passe ne passe par ce script.
compose exec -T postgres sh -c 'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom' </dev/null >"$part"

# Une sauvegarde illisible ne doit jamais remplacer les précédentes : relire sa table des matières.
tables="$(compose exec -T postgres pg_restore --list < "$part" | grep -c ' TABLE DATA ' || true)"
if [[ "${tables:-0}" -eq 0 ]]; then
	echo "Échec : la sauvegarde ne contient aucune table, sauvegardes précédentes conservées" >&2
	exit 1
fi
mv "$part" "$out"

# Rotation : garder les KEEP plus récentes.
ls -1t "$BACKUP_DIR"/db/coach-*.dump | tail -n +"$((KEEP + 1))" | while IFS= read -r old; do
	rm -f -- "$old"
done

echo "Sauvegarde OK : $out ($(du -h "$out" | cut -f1), $tables tables)"
