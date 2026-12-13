#!/usr/bin/env bash
# Installation de l'exécuteur GitHub Actions sur la VM (propriétaire : M1, M1.14, décision 0013).
#
# Sur la VM :
#   sudo GITHUB_REPO_URL=https://github.com/<propriétaire>/<dépôt> bash /opt/coach-kine/infra/vm/install-runner.sh
# Le jeton d'enregistrement (GitHub → dépôt → Settings → Actions → Runners → New self-hosted runner, valable 1 h)
# est demandé sans s'afficher. Sans effet sur ce qui est déjà fait : peut être relancé.
#
# L'exécuteur tourne sous l'utilisateur « deploy » (sans sudo, membre du groupe docker), propriétaire de
# /opt/coach-kine. Il va chercher les jobs chez GitHub par une connexion sortante : aucun port à ouvrir. Il ne
# reçoit que le job « deploy » de .github/workflows/ci.yml (étiquette coach-kine-vm), lancé pour main seulement.
set -euo pipefail

RUNNER_VERSION="2.339.0"
# Empreinte publiée par GitHub pour actions-runner-linux-x64-2.339.0.tar.gz (notes de version et API des releases)
RUNNER_SHA256="f0838d46be1acab720e7d01fdb60ff7b3b5b6c763c3de9d045aadfcbbb4a1599"
REPO_URL="${GITHUB_REPO_URL:?GITHUB_REPO_URL manque : adresse du dépôt GitHub (infra/README.md)}"
RUNNER_USER="${RUNNER_USER:-deploy}"
RUNNER_NAME="${RUNNER_NAME:-coach-kine-vm}"
APP_DIR="${APP_DIR:-/opt/coach-kine}"
RUNNER_DIR="/home/$RUNNER_USER/actions-runner"

[[ "$(id -u)" -eq 0 ]] || { echo "À lancer avec sudo" >&2; exit 1; }
[[ -f "$APP_DIR/infra/docker-compose.prod.yml" ]] || { echo "Dépôt introuvable dans $APP_DIR (variable APP_DIR)" >&2; exit 1; }
[[ -f "$APP_DIR/.env" ]] || { echo "$APP_DIR/.env absent : préparer la VM d'abord (infra/README.md, M1.11)" >&2; exit 1; }

echo "1/4 Utilisateur $RUNNER_USER (groupe docker, sans sudo)"
id "$RUNNER_USER" >/dev/null 2>&1 || useradd --create-home --shell /bin/bash "$RUNNER_USER"
usermod -aG docker "$RUNNER_USER"

echo "2/4 $APP_DIR appartient à $RUNNER_USER (le déploiement y copie le code ; .env en 600)"
chown -R "$RUNNER_USER:$RUNNER_USER" "$APP_DIR"
chmod 600 "$APP_DIR/.env"

echo "3/4 Exécuteur GitHub $RUNNER_VERSION dans $RUNNER_DIR"
if [[ ! -x "$RUNNER_DIR/config.sh" ]]; then
	archive="$(mktemp)"
	trap 'rm -f "$archive"' EXIT
	# HTTPS imposé, redirections comprises (--proto) : le téléchargement ne peut pas basculer en HTTP
	curl --proto '=https' --tlsv1.2 -fsSL -o "$archive" \
		"https://github.com/actions/runner/releases/download/v$RUNNER_VERSION/actions-runner-linux-x64-$RUNNER_VERSION.tar.gz"
	# Une archive dont l'empreinte diffère n'est jamais décompressée
	echo "$RUNNER_SHA256  $archive" | sha256sum --check --quiet
	install -d -m 750 -o "$RUNNER_USER" -g "$RUNNER_USER" "$RUNNER_DIR"
	tar -xzf "$archive" -C "$RUNNER_DIR"
	# tar remet les droits de l'archive (755) sur le dossier : le jeton de l'exécuteur y est rangé
	chmod 750 "$RUNNER_DIR"
	chown -R "$RUNNER_USER:$RUNNER_USER" "$RUNNER_DIR"
	"$RUNNER_DIR/bin/installdependencies.sh"
fi

echo "4/4 Enregistrement auprès de GitHub et service systemd"
cd "$RUNNER_DIR"
if [[ ! -f .runner ]]; then
	read -rsp "Jeton d'enregistrement de l'exécuteur (il ne s'affiche pas) : " token
	echo
	sudo -u "$RUNNER_USER" ./config.sh --unattended --url "$REPO_URL" --token "$token" \
		--name "$RUNNER_NAME" --labels "$RUNNER_NAME" --work _work --replace
	unset token
fi
[[ -f .service ]] || ./svc.sh install "$RUNNER_USER"
./svc.sh start
systemctl is-active --quiet "$(cat .service)" && echo "Exécuteur actif : service $(cat .service)"
echo "Vérifier dans GitHub : Settings → Actions → Runners → $RUNNER_NAME « Idle »."
