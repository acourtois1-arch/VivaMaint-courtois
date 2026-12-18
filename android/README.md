# Courtois Terrain - Android 0.6.0

## Installation et mises à jour

L’APK de distribution garde l’identifiant `fr.courtois.terrain.beta`. Chaque mise à jour doit être
signée avec la même clé et un numéro de version croissant pour conserver les réglages, le catalogue et les saisies.
L’APK de test s’installe séparément sous `fr.courtois.terrain.beta.test`.

Sous Windows, avec le JDK et Android SDK Build-Tools 35.0.0, créez la clé une seule fois
avec `SIGNER_APK.cmd --creer-cle`. Elle est protégée par votre mot de passe et conservée dans
`%LOCALAPPDATA%\CourtoisTerrain\signature`. Gardez une copie protégée de ce fichier.
Pour signer un APK fourni par GitHub Actions, exécutez `SIGNER_APK.cmd chemin\vers\app-release-unsigned.apk`.
Pour compiler et signer depuis le code source, lancez `COMPILER_APK.cmd`. Utilisez cette même clé pour chaque mise à jour.

Les anciens APK debug ont été signés avec des certificats distincts. Pour passer à l’APK de distribution,
synchronisez les saisies en attente, vérifiez leur arrivée sur le serveur et assurez-vous de pouvoir
vous reconnecter avant de désinstaller une ancienne application qui a le même identifiant.
L’APK de test peut être installé à côté pour vérifier la VGP et les documents pendant cette transition.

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
- Version serveur recommandée : Courtois Terrain 0.6.0, branche `release/0.6.0` (API `/api/v1/mobile/equipements/<id>/documents/`).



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

## Compilation sous Windows (double-clic)

Depuis le dossier `android`, double-cliquer sur **`COMPILER_APK.cmd`**.

Prerequis :
- **JDK 17** installe, avec `JAVA_HOME` pointe sur le JDK (ou `java.exe` accessible dans `PATH`).
- **Android SDK Platform 36**, installe via Android Studio ; definir `ANDROID_HOME` si le SDK n'est pas a l'emplacement Windows standard.
- **Gradle 8.11.1** accessible depuis `PATH` (`gradle.bat`), ou le wrapper Gradle si vous l'avez ajoute.

Le script verifie Java 17 et la plateforme Android 35, lance `assembleDebug` et copie le fichier dans :

```text
android\\APK\\Courtois-Terrain-debug.apk
```

En cas d'erreur, la fenetre conserve le message affiche. Aucune modification du serveur Docker n'est necessaire pour compiler.

**Attention :** il s'agit d'une version de developpement signee avec une cle de debug, pas d'un APK de production ; les APK signes avec une autre cle peuvent necessiter une desinstallation avant mise a jour.

## Compilation


En local (SDK Android 35, JDK 17, Gradle 8.11.1) :

```bash
gradle -p android assembleDebug
```

Le fichier attendu est `android/app/build/outputs/apk/debug/app-debug.apk`.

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

Le bundle `app-release.aab` généré par GitHub Actions cible Android 16 (API 36). Pour le soumettre, signez-le avec la clé d’importation déclarée dans Play Console, par exemple via Android Studio.

Le paquet de production utilise `fr.courtois.terrain.beta`. Si vous souhaitez que Google Play mette à jour les installations privées déjà signées avec votre clé Courtois, choisissez cette même clé comme clé de **signature de l’application** lors de la configuration de Play App Signing. La clé d’importation sert au dépôt du bundle. [Guide Play App Signing](https://support.google.com/googleplay/android-developer/answer/9842756)

Pour un premier essai avec l’équipe, utilisez le parcours **Tests internes**. Pour une mise au catalogue public, préparez la fiche, les déclarations, une politique de confidentialité et un accès de démonstration isolé pour la revue Google Play. [Guide Play Console](https://support.google.com/googleplay/android-developer/answer/9859152)
