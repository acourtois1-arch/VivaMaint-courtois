# Courtois Terrain - Android 0.7.0

## Installation et mises à jour

L’APK de distribution garde l’identifiant `fr.courtois.terrain.beta`. Chaque mise à jour doit être
signée avec la même clé et un numéro de version croissant pour conserver les réglages, le catalogue et les saisies.

Les scripts Windows de compilation et de signature sont décrits ci-dessous. L’ancienne commande
`SIGNER_APK.cmd --creer-cle` reste disponible et utilise toujours le même magasin de clés.

Les anciens APK debug ont été signés avec des certificats distincts. Pour passer à l’APK de distribution,
synchronisez les saisies en attente, vérifiez leur arrivée sur le serveur et assurez-vous de pouvoir
vous reconnecter avant de désinstaller une ancienne application qui a le même identifiant.

## Scanner en mode portrait

Tenez le téléphone à la verticale et cadrez le code-barres à l’horizontale. Le scanner général accepte aussi les QR codes. Dans la fiche article, le bouton **Scanner le code-barres** remplit le champ.

## VGP et articles

- **Machines → fiche matériel → Réaliser une VGP** : choisissez une grille, renseignez les points par
  section, puis ajoutez la conclusion. Le brouillon est enregistré sur le téléphone. La VGP finalisée
  est mise en file d’attente et envoyée lors de la synchronisation.
- **Articles → Créer un article → Scanner le code-barres** remplit le champ sans quitter la création.
  Le code reste modifiable à la main.

## Documents de machines

- Depuis la fiche machine, toucher **Documents**, puis **Actualiser la liste depuis le serveur** lors du premier acces.
- Les notices, photos et rapports CT/VGP rattaches a la machine sont proposes.
- Toucher un document : il est telecharge sous authentification HTTPS et ouvert avec un lecteur installe sur Android (PDF, photo, texte, DOCX).
- Une fois telecharge, le fichier et son index sont disponibles hors connexion. Un fichier non telecharge n'est pas disponible sans reseau.
- Les documents restent dans l'espace prive de l'application ; ils sont effaces en changeant de serveur ou en se deconnectant.
- Les fichiers du serveur ne sont jamais exposes via des liens media publics : les endpoints doivent etre accessibles en HTTPS avec le jeton personnel.
- Version serveur recommandée : Courtois Terrain 0.7.0, branche `release/0.7.0` (API `/api/v1/mobile/equipements/<id>/documents/`).



Application Android privee de terrain pour VivaMaint Courtois. Le code Android est dans `android/`. Le backend reste Django dans le meme fork.

## Etat actuel

- Accueil remanie en tableau de bord a deux colonnes de tuiles d'action.
- Les menus Machines et Articles ouvrent desormais la liste complete en cache avec recherche en haut, filtrage a la frappe, pagination par 40 et ouverture des fiches au toucher, sans recherche obligatoire.
- Recherche aussi par immatriculation, reference et codes-barres ; disponible sans reseau.
- Menu **Parametres** centralisant connexion, serveur HTTPS, synchronisation, file d'attente et deconnexion.
- Adresse du serveur configurable dans **Parametres du serveur HTTPS** (avec port optionnel). Certificat public valide obligatoire, aucun contournement TLS.
- Authentification par compte VivaMaint via `/api/v1/mobile/login/` et jeton chiffre dans Android Keystore.
- Telechargement en cache SQLite des fiches equipements, compteurs, articles, codes-barres et stocks du magasin.
- Lecture des QR codes materiel et codes-barres articles a l'aide de ZXing, sans connexion si le catalogue a deja ete synchronise.
- Saisies hors ligne : pannes, relevés, sorties liees a un vehicule/engin, mouvements d'entree de stock.
- Grilles VGP par familles de materiel, avec etats S/NS/SO/NV/NA et observations.
- CT : prise de 1 ou 2 photographies au format pleine resolution, conversion en PDF sur le telephone et envoi differe.
- Historique des mouvements de stock telecharge pour consultation hors connexion.
- Enregistrement des maintenances sur une machine : vidange, filtre, piece, inspection, reparation.
- Sorties de pieces facultatives liees aux maintenances (verification atomique du stock sur le serveur).
- Historique des entretiens synchronise en cache ; nouvelles operations locales affichees en attente.
- Fiches articles : creation, modification, archivage logique et ajout de code-barres, avec conflits de version controles.
- Actions d'administration affichees selon les droits de l'utilisateur, et controlees sur le serveur.
- File d'attente SQLite persistante: chaque commande conserve son `operation_id` UUID jusqu'a confirmation serveur.
- Synchronisation via WorkManager, HTTPS, avec controle des permissions par VivaMaint, et rejets non destructifs des commandes en erreur.

## Limites de cette beta

- Les PDF VGP sont generes sur le serveur et ne sont pas des certificats reglementaires automatiques.
- Les modifications completes du materiel, la gestion detaillee des ordres de travail et les inventaires mobiles restent a developper.
- Le serveur utilise un jeton DRF commun par utilisateur; sa revocation affecte tous ses appareils.
- L'interface ne chiffre pas la base SQLite locale; ne pas mettre d'informations sensibles sur un telephone non gere avant le durcissement.
- Aucune mise en production avant revue de securite, essais de concurrence sur les stocks et verification des migrations et du parcours photo Android.
- Les trames VGP sont des aides de saisie par categorie inspirees de rapports fournis; la competence du verificateur, les essais et l'exhaustivite reglementaire sont a valider.

## Compiler et signer sous Windows

Depuis le dossier `android`, lancez les commandes suivantes. Les fichiers compilés sont copiés dans `android/APK/`.

| Commande | Résultat |
| --- | --- |
| `COMPILER_APK.cmd` | `Courtois-Terrain-debug.apk`, installable à côté de la version de distribution |
| `COMPILER_RELEASE.cmd` | `Courtois-Terrain-release-non-signe.apk` |
| `COMPILER_AAB.cmd` | `Courtois-Terrain-non-signe.aab` |
| `CREER_CLE.cmd` | Crée ou retrouve la clé de signature des APK Courtois Terrain |
| `CREER_CLE.cmd --play` | Crée ou retrouve la clé d’importation dédiée à Courtois Terrain sur Google Play |
| `SIGNER_APK.cmd` | Signe et vérifie l’APK release avec la clé Courtois Terrain |
| `SIGNER_AAB.cmd` | Signe et vérifie le bundle avec la clé d’importation Google Play |

Au double-clic, `SIGNER_AAB.cmd` cherche `APK\Courtois-Terrain-non-signe.aab` et garde la fenêtre
ouverte pour afficher le résultat. Vous pouvez aussi glisser un AAB non signé sur le script.
Le mot de passe est demandé quand le bundle et la clé sont tous deux disponibles. Dans un script
automatisé, définissez `COURTOIS_NO_PAUSE=1` pour ignorer la pause finale.

Les deux commandes de signature acceptent aussi un chemin de fichier entre guillemets, y compris pour
les fichiers non signés téléchargés depuis GitHub Actions. Elles créent un nouveau fichier suffixé
`-signe` à côté de l’original. Pour compiler et signer l’APK en une commande, utilisez `COMPILER_APK.cmd --signe`.

Prérequis de compilation sous Windows

- **JDK 17** recommandé. La détection utilise `JAVA_HOME`, le `PATH` et les emplacements habituels, dont Android Studio. Indiquez `COURTOIS_JDK_HOME` si nécessaire.
- **Android SDK Platform 36**. Indiquez `ANDROID_HOME` si le SDK est installé ailleurs que dans le dossier Windows standard.
- **Accès Internet au premier lancement**. Le lanceur inclus (`gradlew.bat`) télécharge Gradle 8.11.1 et vérifie son empreinte. Il réutilise ensuite la distribution mise en cache.

La signature d’un AAB déjà compilé nécessite uniquement un JDK complet et la clé. Pour l’APK, le script réutilise
les Android Build-Tools installés ou récupère et vérifie `apksigner` depuis Google.

Les clés sont conservées dans `%LOCALAPPDATA%\CourtoisTerrain\signature`. La clé APK existante reste
`courtois-terrain.p12`. La clé d’importation Play est `courtois-terrain-upload.p12`.
Conservez une sauvegarde protégée de chaque clé. Le mot de passe est demandé par le JDK lors de la signature.

## Deploiement serveur (staging uniquement)

Apres sauvegarde de la base, sur un environnement de test utilisant le fork:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py migrate --noinput
pytest -q
```

Verifier les routes `/api/v1/mobile/login/`, `/api/v1/mobile/operations/`,
`/api/v1/mobile/articles/`, `/api/v1/controles/`. Ne pas exposer les URL de photos/documents autrement que via les vues autorisees.

## Synchronisation

La lecture renvoie toujours des donnees appartenant a l'entreprise courante. Les operations passent par les services Django existants:

- `request.create`: `requests.create`
- `meter.record`: `meters.record`
- `control.record`: `assets.manage`
- `stock.issue`, `stock.receive`: `stock.move`
- `maintenance.record`: `workorders.execute` ou `workorders.manage` ou `assets.manage`; `stock.move` additionnel pour utiliser une piece.
- `item.create`, `item.update`, `item.archive`: `inventory.manage`

Les commandes sont atomiques. Si la meme commande est renvoyee avec le meme UUID et la meme empreinte, le serveur retourne la reponse deja enregistree. Les refus 400/403/404/409 restent dans la file pour diagnostic. Le telephone affiche l'etat sans effacer les operations en attente.

Le stock cote mobile est une photographie de la derniere synchronisation. Les sorties sont **toujours revalidees** sur le serveur pour eviter le stock negatif. Une sortie peut etre refusee si du stock a ete consomme entre-temps.


## Google Play

Le bundle cible Android 16 (API 36). Pour un premier dépôt avec une clé d’importation dédiée,
exécutez `CREER_CLE.cmd --play`, `COMPILER_AAB.cmd`, puis `SIGNER_AAB.cmd`. Importez
`APK\Courtois-Terrain-signe.aab` dans Play Console. Pour une application déjà enregistrée, reprenez
la clé d’importation déclarée dans Play Console. Si c’est la clé APK Courtois Terrain, utilisez
`SIGNER_AAB.cmd "APK\Courtois-Terrain-non-signe.aab" --cle-application`. Pour une mise à jour,
augmentez le `versionCode` dans `android/app/build.gradle` au-delà du dernier code publié.

Le paquet de production utilise `fr.courtois.terrain.beta`. Si vous souhaitez que Google Play mette à jour les installations privées déjà signées avec votre clé Courtois, choisissez cette même clé comme clé de **signature de l’application** lors de la configuration de Play App Signing. La clé d’importation sert au dépôt du bundle. [Guide Play App Signing](https://support.google.com/googleplay/android-developer/answer/9842756)

Pour un premier essai avec l’équipe, utilisez le parcours **Tests internes**. Pour une mise au catalogue public, préparez la fiche, les déclarations, une politique de confidentialité et un accès de démonstration isolé pour la revue Google Play. [Guide Play Console](https://support.google.com/googleplay/android-developer/answer/9859152)
