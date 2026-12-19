# Courtois GMAO / Courtois Terrain

## 0.7.0 — Dossiers Pro, Perso et Clients

- Administration des dossiers et des comptes, avec séparation des équipements, entretiens, stocks et documents.
- Sélecteur de dossier dans le bandeau web et Android. Les comptes clients restent dans leur dossier.
- Nouveau formulaire web pour saisir un entretien, et droit dédié dans les rôles.
- Migration Django 0004 de l’application accounts. Les données existantes restent dans le dossier professionnel.

## 0.6.0 — Courtois Terrain

- Le web et Android portent le nom **Courtois Terrain** et affichent la version 0.6.0.
- Le scanner Android fonctionne en mode portrait pour les codes-barres horizontaux et les QR codes.
- La compilation produit un APK pour la distribution directe et un bundle AAB ciblant Android 16 (API 36).
- Le README principal du fork s’ouvre en français.

## Android 0.5.1 — PDF, scan et saisie des VGP

- Les rapports CT/VGP sont conservés avec une extension `.pdf` et ouverts en tant que PDF. Les anciens fichiers du cache sont repris s’ils contiennent bien un PDF.
- Scan du code-barres directement depuis la création ou la modification d’un article.
- Saisie VGP par sections, avec progression, brouillon local, observations et conclusion en fin de parcours.
- APK de distribution à signer avec une clé privée durable. APK de test installable en parallèle.
- Compatible avec le serveur Courtois 0.5.0.

## 0.5.0 — Documents et échéances des contrôles

- Les routes Documents sont reprises dans une version serveur identifiable. Le script de mise à jour vérifie leur présence dans le conteneur après reconstruction.
- Sur le web, les rapports CT/VGP disponibles figurent aussi dans **Documents** sur la fiche équipement.
- Le menu **Échéances des contrôles** affiche, par équipement, le dernier CT, la dernière VGP et le dernier autre contrôle. Filtrer par type et trier par échéance. Les dates absentes restent visibles.
- Android indique quoi vérifier lorsqu’une actualisation des documents renvoie HTTP 404. Le serveur et l’APK affichent 0.5.0.
- Aucune migration de base de données supplémentaire. Les données, fichiers joints et réglages HTTPS existants sont conservés lors d’une mise à jour.

## 0.4.1-beta.1 - Documents mobiles et corrections administrateur

- Une action **Documents** dans la fiche machine Android donne acces aux notices, fichiers joints et rapports VGP/CT du serveur.
- Telechargement sur canal HTTPS authentifie, contenu sans URL publique ; copie privee sur le telephone pour consultation hors connexion apres telechargement.
- La liste des documents d'une machine est mise en cache pour naviguer hors ligne ; le bouton d'actualisation recharge les references en ligne.
- Le cache de documents est efface lors de la deconnexion et du changement de serveur.
- La page **Parametres > Corrections de saisie** comporte deja les maintenances et releves (annulations non destructives) et donne maintenant acces aux OT ouverts a annuler.
- Fiche d'equipement web : administrateur peut « Retirer du parc » en conservant toutes les traces ; « Supprimer definitivement » est volontairement bloque des qu'un document ou une donnee liee existe.
- Les documents VGP restent des fiches de verification internes ; la suppression des controles reglementaires valides n'est pas proposee.
- Aucun changement de schema de base, APK debug v0.4.1.
- Deploiement : mise a jour du serveur requise pour les nouveaux endpoints documents ; sauvegarde conseillee.

## 0.4.0-beta.1 - VGP avancee, calendrier et saisie mobile

- Android : calendrier natif pour dates de maintenance, VGP, CT ; listes de selection pour resultat et periodicite.
- Android : recherche d'article depuis le catalogue hors ligne au lieu d'imposer la saisie manuelle de la reference ; choix du magasin par liste.
- CT / VGP web + Android : periodicite explicite de 3, 6, 12 ou 24 mois (ou date manuelle), echeance calculee par le serveur avec gestion des fins de mois. Le choix reste sous la responsabilite de l'utilisateur selon le regime applicable.
- Nouvelle grille VGP detaillee `grue_tour`, construite a partir des exemples de rapports utilisateurs : installation, chemin de roulement, structure, acces, mecanismes, securites et essais.
- Saisie de chaque point via deux menus Etat/Presence et Essai pour la grille grue, plus observation individuelle.
- Grilles disponibles sur Android apres synchronisation, saisie possible sans connexion, puis transmission au serveur avec les autres operations.
- PDF interne existant preserve ; il affiche les deux colonnes et les groupes pour la nouvelle grille grue.
- Migration Django `assets 0008_control_interval`, nouveaux tests de calendrier et de grille.
- La saisie de mise en service n'est pas encore un processus de validation reglementaire autonome : un rapport de mise en service requiert les examens et preuves correspondant au cas precis.
- Ne pas utiliser les periodes comme conseil reglementaire automatique, notamment pour les CT des vehicules.

## 0.3.2-beta.1 — interventions et corrections administrateur

- Menu **Maintenances réalisées** dans Interventions : vidanges, réparations, changements de pièces et historique terrain, en parallèle des OT.
- Maintenances rapides visibles aussi dans l'onglet Interventions de la fiche machine.
- Menu réservé aux administrateurs de l'entreprise **Paramètres > Corrections de saisie**.
- Annulation auditée des maintenances et relevés heures/km : motif, auteur, date conservés ; aucune suppression définitive.
- Correction stock automatique en cas de maintenance avec pièce consommée, par un mouvement compensatoire tracé.
- Recalcul de la dernière valeur de compteur à partir des relevés encore actifs.
- Sync Android : exclusion des maintenances annulées au prochain téléchargement.
- Migration serveur `assets 0007_correction_audit`; application Android inchangée.

## 0.3.1-beta.1

- Catalogue machines et articles accessible en liste, sans passer par une fenetre de recherche.
- Barre de recherche persistante en haut, filtrage instantane par code, designation, immatriculation, code-barres et autres champs en cache.
- Resultats par pages de 40 pour eviter de saturer le telephone ; fonctionnement hors connexion.
- Navigation retour vers la liste depuis une fiche machine ou article.
- Aucun changement cote API/Django ni migration de base de donnees.

## 0.3.0-beta.1 (en developpement)

- Nouvelle interface Android : accueil en tableau de bord a tuiles 2 colonnes, boutons et champs ameliores.
- Ecran Parametres dedie : serveur HTTPS, connexion, deconnexion, synchronisation et file d'attente.
- Maintenance depuis la fiche machine (vidange, filtre, piece, inspection, reparation) avec date, travaux et compteur.
- Sortie de piece facultative dans la meme transaction : stock actualise et lie au materiel et a l'historique.
- Historique des entretiens consultable sur Android hors connexion et sur la fiche equipement web.
- Catalogue articles Android : creer, modifier, archiver (suppression logique), prix, unite, min/max, note, code-barres.
- Controle de concurrence : une modification hors connexion n'ecrase pas une fiche deja changee par un autre utilisateur.
- Droits de gestion article, stock et maintenance respectes dans l'interface et verifies au serveur.
- Synchronisation hors connexion : journal maintenance et commandes articles avec UUID stables.
- Migration assets 0006, Android SQLite v5 ; recette CI et tests sur branche de travail.

**Attention :** l'archivage d'un article ne supprime pas ses mouvements historiques. Aucune mise en production avant verification de la CI et sauvegarde des donnees.

## 0.2.0-beta.1 (en developpement)

- Version distincte de VivaMaint amont : Courtois GMAO et Courtois Terrain.
- Identite graphique bleu nuit / bleu / orange et icone native Android.
- Evolution du magasin et de l'association de pieces aux vehicules et engins.
- Preparation des controles internes VGP a partir des exemples fournis, en conservant observations et traçabilite.
- Evolutions hors connexion et documents en cours : ne pas installer cette branche en production sans valider les tests.

## Historique

- Base : VivaMaint 1.1.1, et extensions Courtois 0.1.0-beta.
- Projet amont sous licence AGPL-3.0 ; conserver les mentions et l'acces au code source modifie.
