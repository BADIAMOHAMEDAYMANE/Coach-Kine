#!/usr/bin/env bash
# Copie des sauvegardes hors de la VM, sur le poste de M1 (propriétaire : M1, M1.11).
# À lancer chaque semaine et avant chaque démo, depuis une adresse autorisée sur le port 22 (infra/README.md).
#
#   export VM_HOST=<nom DNS de la VM>        # voir infra/README.md, « Caractéristiques »
#   infra/vm/pull-backup.sh
#
# 1. lance backup.sh sur la VM (sauvegarde de la base à l'instant) ;
# 2. copie les sauvegardes de la base dans $DEST/db/ (les anciennes restent sur le poste) ;
# 3. synchronise le volume « videos » dans $DEST/videos/ (seuls les nouveaux fichiers sont transférés ; une vidéo
#    effacée sur la VM reste sur le poste).
#
# $DEST contient des vidéos de patients et les empreintes des mots de passe : hors du dépôt et hors d'un dossier
# synchronisé (iCloud, Drive), sur un disque chiffré (FileVault). Restauration : infra/README.md, « Sauvegardes ».
set -euo pipefail

VM_HOST="${VM_HOST:?VM_HOST manque : export VM_HOST=<nom DNS de la VM> (infra/README.md)}"
VM_USER="${VM_USER:-azureuser}"
SSH_KEY="${SSH_KEY:-$HOME/.ssh/coach-kine-vm_key.pem}"
DEST="${DEST:-$HOME/coach-kine-backups}"
REMOTE_REPO="${REMOTE_REPO:-/opt/coach-kine}"
REMOTE_BACKUPS="${REMOTE_BACKUPS:-/var/backups/coach-kine}"
VIDEOS_VOLUME="${VIDEOS_VOLUME:-coach-kine_videos}"

[[ -f "$SSH_KEY" ]] || { echo "Clé SSH introuvable : $SSH_KEY (variable SSH_KEY)" >&2; exit 1; }

ssh_opts=(-i "$SSH_KEY" -o IdentitiesOnly=yes -o ConnectTimeout=10)
remote() { ssh -n "${ssh_opts[@]}" "$VM_USER@$VM_HOST" "$@"; }

if ! remote true 2>/dev/null; then
	echo "Connexion SSH impossible. VM démarrée (portail Azure) ? Adresse de ce poste dans la règle SSH du port 22 ?" >&2
	exit 1
fi

umask 077
mkdir -p "$DEST/db" "$DEST/videos"
chmod 700 "$DEST"

echo "1/3 Sauvegarde de la base sur la VM"
remote "sudo $REMOTE_REPO/infra/vm/backup.sh"

echo "2/3 Copie des sauvegardes de la base"
rsync -a -e "ssh ${ssh_opts[*]}" --rsync-path="sudo rsync" \
	"$VM_USER@$VM_HOST:$REMOTE_BACKUPS/db/" "$DEST/db/"

echo "3/3 Synchronisation des vidéos"
videos_dir="$(remote "sudo docker volume inspect --format '{{.Mountpoint}}' $VIDEOS_VOLUME")"
rsync -a -e "ssh ${ssh_opts[*]}" --rsync-path="sudo rsync" \
	"$VM_USER@$VM_HOST:$videos_dir/" "$DEST/videos/"

latest="$(ls -1t "$DEST"/db/coach-*.dump | head -n 1)"
echo "Terminé : $DEST"
echo "  dernière sauvegarde de la base : $(basename "$latest") ($(du -h "$latest" | cut -f1))"
echo "  vidéos : $(find "$DEST/videos" -type f | wc -l | tr -d ' ') fichiers ($(du -sh "$DEST/videos" | cut -f1))"
