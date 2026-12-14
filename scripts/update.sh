#!/bin/sh
# Mise à jour d'VivaMaint (Linux), en une commande, depuis le dossier d'VivaMaint :
#   sh scripts/update.sh
# Récupère la nouvelle version (git pull si le dossier est un dépôt Git ; sinon copiez-la avant),
# sauvegarde, reconstruit et redémarre. Les migrations s'appliquent au redémarrage.
set -e
cd "$(dirname "$0")/.."
if docker compose version >/dev/null 2>&1; then
  compose_command="docker compose"
elif command -v docker-compose >/dev/null 2>&1; then
  compose_command="docker-compose"
else
  echo "Docker Compose est introuvable." >&2
  exit 1
fi

compose() {
  if [ -f docker-compose.saas.yml ] && grep -q "^EASYMAINT_DEPLOYMENT_MODE=saas" .env 2>/dev/null; then
    set -- -f docker-compose.yml -f docker-compose.saas.yml "$@"
  fi
  $compose_command "$@"
}

if [ -d .git ]; then
  printf '\n== Récupération de la nouvelle version (git pull)\n'
  git pull --ff-only
fi

printf '\n== Sauvegarde avant mise à jour\n'
if ! compose exec -T backup sh /scripts/backup_daemon.sh --maintenant; then
  printf "La sauvegarde a échoué. Continuer quand même ? (OUI pour continuer) "
  read -r answer
  [ "$answer" = "OUI" ] || { echo "Mise à jour annulée."; exit 1; }
fi

printf '\n== Reconstruction et redémarrage\n'
compose up -d --build --remove-orphans
compose ps

printf '\n== Vérification de la version et de la route Documents\n'
compose exec -T web python manage.py shell -c '
from django.conf import settings
from django.urls import resolve
print(settings.EASYMAINT_VERSION, "-", resolve("/api/v1/mobile/equipements/1/documents/").url_name)
'
printf '\nMise à jour terminée. La version installée s'"'"'affiche en bas du menu (lien « À propos »).\n'
