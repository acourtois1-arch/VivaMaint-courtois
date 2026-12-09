# Installer VivaMaint Courtois en TEST sans toucher a la production

La recette doit avoir ses propres conteneurs, base PostgreSQL, volumes, cle Django et nom DNS. Ne pas mettre a jour l'instance de production pour tester.

## 1. Recuperer la branche sur le serveur Debian (Docker deja installe)

```bash
sudo mkdir -p /opt/vivamaint-courtois-test
sudo chown "$USER:$USER" /opt/vivamaint-courtois-test
git clone --branch feature/courtois-parc-stock-mobile \
  https://github.com/acourtois1-arch/VivaMaint-courtois.git \
  /opt/vivamaint-courtois-test
cd /opt/vivamaint-courtois-test
cp .env.example .env
chmod 600 .env
```

Definir des secrets distincts de la production, par exemple avec `python3 -c 'import secrets; print(secrets.token_urlsafe(50))'` pour `DJANGO_SECRET_KEY` et un autre pour `POSTGRES_PASSWORD`.

Dans `.env`, personnaliser :

```dotenv
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,gmao-test.entreprise-courtois-88.fr
DJANGO_CSRF_TRUSTED_ORIGINS=https://gmao-test.entreprise-courtois-88.fr
POSTGRES_DB=vivamaint_courtois_test
POSTGRES_USER=vivamaint_test
EASYMAINT_DEPLOYMENT_MODE=onprem
EASYMAINT_PORT=18081
EASYMAINT_BEHIND_PROXY=true
EASYMAINT_USE_HTTPS=true
EASYMAINT_TIME_ZONE=Europe/Paris
EASYMAINT_LANGUAGE=fr
EASYMAINT_REQUIREMENTS=base
EASYMAINT_SOURCE_URL=https://github.com/acourtois1-arch/VivaMaint-courtois
```

Attention : adapter la zone DNS et le domaine de test a votre installation. **Ne reutilisez pas le domaine de production** pour l'essai. Le service Compose de recette n'ecoute que sur 127.0.0.1:18081.

## 2. Demarrer les conteneurs de recette

```bash
cd /opt/vivamaint-courtois-test
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml config --quiet
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml up -d --build
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml ps
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml logs --tail=80 web
```

Le conteneur web applique automatiquement les migrations a son demarrage, **uniquement dans la base de test**.

Creer ensuite une societe et un compte administrateur propres a cette recette :

```bash
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml exec web \
  python manage.py create_tenant --name "Courtois TEST" --code "courtois-test" --admin "admin-test"
```

Une base de demonstration peut etre ajoutee **uniquement sur la recette**, avec `load_demo`.

## 3. Exposer la recette en HTTPS derriere Nginx (YunoHost)

Faire pointer `gmao-test.entreprise-courtois-88.fr` vers le serveur, puis utiliser un vhost Nginx distinct avec un certificat TLS valide et proxy vers `http://127.0.0.1:18081` :

```nginx
location / {
    proxy_pass http://127.0.0.1:18081;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-Proto https;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
}
```

Ce bloc est un **exemple a inserer dans la configuration du domaine de test gere par YunoHost**, pas un vhost complet. Conserver le certificat et la configuration propres a YunoHost, sans toucher au domaine existant.

Depuis un poste distant, verifier `https://gmao-test.entreprise-courtois-88.fr/compte/connexion/`.

## 4. Configurer Android

Installer le nouvel APK de test (Actions GitHub, workflow Courtois Terrain APK, artefact APK de debug).

Dans Courtois Terrain : `Parametres du serveur HTTPS` -> `https://gmao-test.entreprise-courtois-88.fr` -> Enregistrer -> Se connecter avec le compte de la recette -> Synchroniser maintenant.

Le changement de domaine est refuse s'il y a des operations en attente ou un jeton de connexion actif ; se deconnecter d'abord. Le certificat HTTPS doit etre reconnu par Android (aucun certificat autosigne accepte dans cette beta).

Tester QR, stock et compteurs avec les donnees de recette seulement. Les operations hors ligne se rejouent lors du retour du reseau.

## 5. Mettre a jour la recette

```bash
cd /opt/vivamaint-courtois-test
git pull --ff-only
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml up -d --build
```

## 6. Arreter la recette

```bash
docker compose -p vivamaint-courtois-test -f docker-compose.staging.yml down
```

**Ne pas utiliser `down -v`** : cette option effacerait les volumes PostgreSQL et media de test.

## Points de securite importants

- L'application est en beta; installer uniquement en environnement de recette avec comptes et donnees de test.
- Utiliser une URL HTTPS valide, un DNS distinct, des mots de passe distincts et des volumes separes.
- La base locale Android n'est pas encore chiffree; eviter les donnees sensibles.
- Un jeton API DRF est partage par utilisateur: une revocation du jeton impacte tous ses appareils.
- Ne pas recopier une base de production avec identifiants, documents ou donnees personnelles sans evaluation prealable.
