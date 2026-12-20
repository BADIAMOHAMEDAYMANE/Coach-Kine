#!/usr/bin/env bash
# La VM est-elle prête ? (propriétaire : M1, M1.11) À relancer après chaque déploiement et avant chaque démo.
#
# Sur la VM : sudo /opt/coach-kine/infra/vm/check.sh    → code de sortie 0 si aucun ÉCHEC
# N'affiche jamais la valeur d'un secret. « ATTENTION » signale un réglage à faire avant la mise en ligne (M1.16).
set -uo pipefail

REPO_DIR="${REPO_DIR:-/opt/coach-kine}"
COMPOSE_FILE="${COMPOSE_FILE:-$REPO_DIR/infra/docker-compose.prod.yml}"
ENV_FILE="${ENV_FILE:-$REPO_DIR/.env}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/coach-kine}"

failures=0
warnings=0
ok() { printf '  ok         %s\n' "$1"; }
fail() { printf '  ÉCHEC      %s\n' "$1"; failures=$((failures + 1)); }
warn() { printf '  ATTENTION  %s\n' "$1"; warnings=$((warnings + 1)); }
check() {
	local label="$1"
	shift
	if "$@" >/dev/null 2>&1; then ok "$label"; else fail "$label"; fi
}
# Valeur d'une variable du .env (dernière ligne qui la définit, guillemets retirés), jamais affichée.
env_value() { grep -E "^$1=" "$ENV_FILE" 2>/dev/null | tail -n 1 | cut -d= -f2- | sed -e 's/^["'\'']//' -e 's/["'\'']$//'; }
compose() { docker compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" "$@"; }

[[ "$(id -u)" -eq 0 ]] || { echo "À lancer avec sudo" >&2; exit 1; }

echo "Système"
check "Docker actif" systemctl is-active --quiet docker
check "Docker lancé au démarrage de la VM" systemctl is-enabled --quiet docker
check "Mises à jour de sécurité automatiques (unattended-upgrades)" \
	sh -c 'apt-config dump | grep -q "^APT::Periodic::Unattended-Upgrade \"1\";" && systemctl is-active --quiet unattended-upgrades'
used="$(df --output=pcent / | tail -n 1 | tr -dc '0-9')"
if [[ "$used" -lt 80 ]]; then
	ok "Disque : $used % utilisés"
else
	fail "Disque : $used % utilisés (80 % au plus : docker image prune -f ; docker builder prune -f)"
fi

echo "Accès SSH (port 22 ouvert à toutes les adresses : clé seule, décision 0014)"
sshd_settings="$(sshd -T 2>/dev/null)"
for setting in "passwordauthentication no" "kbdinteractiveauthentication no" "permitrootlogin no" \
	"pubkeyauthentication yes"; do
	if grep -qx "$setting" <<<"$sshd_settings"; then
		ok "sshd : $setting"
	else
		fail "sshd : « $setting » attendu (relancer setup.sh ; « Réinitialiser le mot de passe » d'Azure ?)"
	fi
done
check "fail2ban actif, prison sshd" fail2ban-client status sshd

echo "Fichier .env ($ENV_FILE)"
if [[ ! -f "$ENV_FILE" ]]; then
	fail ".env absent : le créer à partir de .env.example (infra/README.md)"
else
	mode="$(stat -c %a "$ENV_FILE")"
	if [[ "$mode" = 600 ]]; then ok "droits 600"; else fail "droits $mode : chmod 600 $ENV_FILE"; fi

	empty=""
	for var in POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB DATABASE_URL JWT_SECRET API_DOMAIN ALLOWED_ORIGINS \
		AI_MODE MLFLOW_TRACKING_URI GRAFANA_ADMIN_PASSWORD; do
		[[ -n "$(env_value "$var")" ]] || empty="$empty $var"
	done
	if [[ -z "$empty" ]]; then ok "variables obligatoires remplies"; else fail "variables vides :$empty"; fi

	if grep -q 'change-me' "$ENV_FILE"; then
		fail "mot de passe d'exemple « change-me » encore présent (POSTGRES_PASSWORD, DATABASE_URL)"
	else
		ok "aucun mot de passe d'exemple"
	fi

	jwt="$(env_value JWT_SECRET)"
	if [[ "${#jwt}" -ge 32 ]]; then ok "JWT_SECRET : 32 caractères au moins"; else fail "JWT_SECRET trop court (32 caractères au moins)"; fi

	pg_password="$(env_value POSTGRES_PASSWORD)"
	case "$(env_value DATABASE_URL)" in
		*"@postgres:5432/"*) ok "DATABASE_URL vers le conteneur postgres" ;;
		*) fail "DATABASE_URL ne vise pas le conteneur postgres (…@postgres:5432/…)" ;;
	esac
	case "$(env_value DATABASE_URL)" in
		*":$pg_password@"*) ok "DATABASE_URL utilise POSTGRES_PASSWORD" ;;
		*) warn "DATABASE_URL n'utilise pas POSTGRES_PASSWORD (ou le mot de passe y est encodé)" ;;
	esac

	case "$(env_value ALLOWED_ORIGINS)" in
		https://*) ok "ALLOWED_ORIGINS en HTTPS" ;;
		*) warn "ALLOWED_ORIGINS n'est pas l'adresse HTTPS de Vercel (à régler à M1.16)" ;;
	esac
	if [[ "$(env_value DEMO_MODE)" = 1 ]]; then
		warn "DEMO_MODE=1 : comptes de seed.json (mots de passe publics) créés au démarrage ; 0 avant la mise en ligne"
	else
		ok "DEMO_MODE désactivé"
	fi
	case "$(env_value MLFLOW_TRACKING_URI)" in
		https://dagshub.com/*) ok "MLFLOW_TRACKING_URI vers DagsHub" ;;
		*) warn "MLFLOW_TRACKING_URI ne vise pas DagsHub (modèles introuvables en AI_MODE=local)" ;;
	esac
fi

echo "Services (infra/docker-compose.prod.yml)"
for service in caddy backend postgres prometheus grafana; do
	id="$(compose ps -q "$service" 2>/dev/null)"
	if [[ -z "$id" ]]; then
		fail "$service : absent (docker compose ... up -d --build)"
		continue
	fi
	state="$(docker inspect -f '{{.State.Status}}{{if .State.Health}} {{.State.Health.Status}}{{end}}' "$id")"
	case "$state" in
		"running" | "running healthy") ok "$service : $state" ;;
		*) fail "$service : $state" ;;
	esac
	restart="$(docker inspect -f '{{.HostConfig.RestartPolicy.Name}}' "$id")"
	[[ "$restart" = unless-stopped ]] || fail "$service : redémarrage « $restart » (unless-stopped attendu)"
	logs="$(docker inspect -f '{{index .HostConfig.LogConfig.Config "max-size"}}' "$id")"
	[[ -n "$logs" ]] || fail "$service : journaux sans limite de taille (recréer le conteneur : up -d)"
done

connections="$(compose exec -T backend python -m app.check_connections </dev/null 2>&1)"
if printf '%s' "$connections" | grep -q "Base OK" && printf '%s' "$connections" | grep -q "Stockage OK"; then
	ok "API : base et stockage joignables (app.check_connections)"
else
	fail "API : app.check_connections en échec (le lancer à la main pour voir le message)"
fi
domain="$(env_value API_DOMAIN)"
if [[ -n "$domain" ]] && curl -fsS --max-time 10 "https://$domain/health" >/dev/null 2>&1; then
	ok "HTTPS : https://$domain/health répond"
else
	fail "HTTPS : https://${domain:-<API_DOMAIN>}/health ne répond pas (docker compose logs caddy)"
fi

echo "Surveillance (décision 0016)"
# Prometheus lit-il l'API ? up vaut 1 quand la dernière lecture de /metrics a réussi
up="$(compose exec -T prometheus wget -qO- 'http://localhost:9090/api/v1/query?query=up%7Bjob%3D%22coach-kine-api%22%7D' \
	</dev/null 2>/dev/null)"
if printf '%s' "$up" | grep -q '"value":\[[0-9.]*,"1"\]'; then
	ok "Prometheus lit /metrics de l'API"
else
	fail "Prometheus ne lit pas /metrics de l'API (M4.24 déployée ? docker compose logs prometheus)"
fi
if [[ -n "$domain" ]]; then
	code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 10 "https://$domain/metrics")"
	if [[ "$code" = 404 ]]; then ok "/metrics refusé de l'extérieur (404)"; else fail "https://$domain/metrics répond $code (404 attendu : infra/Caddyfile)"; fi
fi

echo "Comptes (M1.16 ; des nombres, jamais d'e-mail)"
# Comptes actifs avec un mot de passe utilisable (empreinte bcrypt « $2… ») ; patient ajouté par un kiné : « ! »
accounts="$(compose exec -T postgres sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tA -F "|"' 2>/dev/null <<'SQL'
select count(*) filter (where email like '%@demo.local'),
       count(*) filter (where active and role = 'admin' and password_hash like '$2%'),
       count(*) filter (where active and role = 'kine' and password_hash like '$2%'),
       count(*) filter (where active and role = 'patient' and password_hash not like '$2%')
from users;
SQL
)"
if [[ ! "$accounts" =~ ^[0-9]+\|[0-9]+\|[0-9]+\|[0-9]+$ ]]; then
	fail "comptes illisibles (table users absente ? l'API la crée à son démarrage)"
else
	IFS='|' read -r demo admins kines no_password <<<"$accounts"
	if [[ "$demo" -eq 0 ]]; then
		ok "aucun compte de démo (@demo.local)"
	elif [[ "$(env_value DEMO_MODE)" != 1 ]]; then
		fail "$demo compte(s) @demo.local en base sans DEMO_MODE : mots de passe publics (vider la base, infra/README.md)"
	fi
	create_user="python -m app.create_user" # backend/README.md
	if [[ "$admins" -gt 0 ]]; then
		ok "$admins compte(s) admin"
	else
		warn "aucun compte admin : $create_user <e-mail> --role admin --name …"
	fi
	if [[ "$kines" -gt 0 ]]; then
		ok "$kines compte(s) kiné"
	else
		warn "aucun compte kiné : $create_user <e-mail> --role kine --name …"
	fi
	if [[ "$no_password" -eq 0 ]]; then
		ok "aucun patient sans mot de passe"
	else
		warn "$no_password patient(s) ajouté(s) par leur kiné sans mot de passe : $create_user <e-mail du patient>"
	fi
fi

echo "Déploiement continu (M1.14)"
runner_service_file="/home/deploy/actions-runner/.service"
if [[ -f "$runner_service_file" ]]; then
	check "exécuteur GitHub actif ($(cat "$runner_service_file"))" systemctl is-active --quiet "$(cat "$runner_service_file")"
	owner="$(stat -c %U "$REPO_DIR")"
	if [[ "$owner" = deploy ]]; then ok "$REPO_DIR appartient à deploy"; else fail "$REPO_DIR appartient à $owner (deploy attendu : install-runner.sh)"; fi
else
	warn "exécuteur GitHub pas installé : sudo GITHUB_REPO_URL=… bash $REPO_DIR/infra/vm/install-runner.sh"
fi

echo "Sauvegardes ($BACKUP_DIR)"
check "minuteur coach-kine-backup.timer actif" systemctl is-active --quiet coach-kine-backup.timer
if systemctl is-failed --quiet coach-kine-backup.service; then
	fail "dernière sauvegarde en échec : journalctl -u coach-kine-backup.service"
fi
latest="$(ls -1t "$BACKUP_DIR"/db/coach-*.dump 2>/dev/null | head -n 1)"
if [[ -z "$latest" ]]; then
	fail "aucune sauvegarde : sudo $REPO_DIR/infra/vm/backup.sh"
else
	age_h=$((($(date +%s) - $(stat -c %Y "$latest")) / 3600))
	if [[ "$age_h" -le 48 ]]; then
		ok "dernière sauvegarde : $(basename "$latest") (il y a $age_h h)"
	else
		warn "dernière sauvegarde : $(basename "$latest"), il y a $age_h h (VM arrêtée ?)"
	fi
fi

echo
if [[ "$failures" -eq 0 ]]; then
	echo "VM prête : 0 échec, $warnings point(s) d'attention."
	exit 0
fi
echo "VM pas prête : $failures échec(s), $warnings point(s) d'attention."
exit 1
