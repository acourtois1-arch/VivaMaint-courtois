# Courtois GMAO / Courtois Terrain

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
