#!/usr/bin/env bash
# Préparation de la VM (propriétaire : M1, M1.11) : Docker au démarrage, mises à jour de sécurité automatiques,
# sauvegarde quotidienne de la base. Sans effet si c'est déjà fait : à relancer après chaque mise à jour de infra/vm/.
#
# Sur la VM, une fois le dépôt à jour dans /opt/coach-kine : sudo bash /opt/coach-kine/infra/vm/setup.sh
# Puis vérifier : sudo /opt/coach-kine/infra/vm/check.sh
#
# Pas de redémarrage automatique après une mise à jour du noyau : la VM est arrêtée chaque soir (23:00 UTC) et
# redémarrée à la main, ce qui applique les mises à jour en attente.
set -euo pipefail

REPO_DIR="${REPO_DIR:-/opt/coach-kine}"
BACKUP_DIR="${BACKUP_DIR:-/var/backups/coach-kine}"

[[ "$(id -u)" -eq 0 ]] || { echo "À lancer avec sudo" >&2; exit 1; }
[[ -f "$REPO_DIR/infra/docker-compose.prod.yml" ]] || { echo "Dépôt introuvable dans $REPO_DIR (variable REPO_DIR)" >&2; exit 1; }
export DEBIAN_FRONTEND=noninteractive

echo "1/5 Docker lancé au démarrage de la VM (les conteneurs repartent seuls : restart unless-stopped)"
systemctl enable --now containerd.service docker.service

echo "2/5 Mises à jour de sécurité automatiques (unattended-upgrades)"
missing=""
dpkg -s unattended-upgrades >/dev/null 2>&1 || missing="$missing unattended-upgrades"
command -v rsync >/dev/null 2>&1 || missing="$missing rsync"
if [[ -n "$missing" ]]; then
	apt-get update -q
	# shellcheck disable=SC2086 # liste de paquets volontairement découpée
	apt-get install -y -q $missing
fi
cat > /etc/apt/apt.conf.d/20auto-upgrades <<'EOF'
// Installé par infra/vm/setup.sh (Coach-Kine, M1.11) : listes des paquets et mises à jour de sécurité chaque jour
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
systemctl enable --now unattended-upgrades.service apt-daily.timer apt-daily-upgrade.timer

echo "3/5 Fichier .env lisible par son propriétaire seul"
if [[ -f "$REPO_DIR/.env" ]]; then
	chmod 600 "$REPO_DIR/.env"
else
	echo "  ATTENTION : $REPO_DIR/.env absent : le créer à partir de .env.example (infra/README.md)"
fi

echo "4/5 Dossier des sauvegardes : $BACKUP_DIR (root seul)"
install -d -m 700 -o root -g root "$BACKUP_DIR" "$BACKUP_DIR/db"
chmod 755 "$REPO_DIR"/infra/vm/*.sh

echo "5/5 Sauvegarde quotidienne (minuteur systemd coach-kine-backup.timer)"
sed "s#/opt/coach-kine#$REPO_DIR#g" "$REPO_DIR/infra/vm/coach-kine-backup.service" > /etc/systemd/system/coach-kine-backup.service
install -m 644 "$REPO_DIR/infra/vm/coach-kine-backup.timer" /etc/systemd/system/coach-kine-backup.timer
chmod 644 /etc/systemd/system/coach-kine-backup.service
systemctl daemon-reload
systemctl enable --now coach-kine-backup.timer

echo "Terminé. Prochaine sauvegarde :"
systemctl list-timers coach-kine-backup.timer --no-pager | head -n 2
