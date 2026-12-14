"""Grilles de controle internes inspirees des familles d'examens des rapports fournis.

Ces grilles sont des aides de saisie et ne suffisent pas, a elles seules,
a attester la conformite reglementaire ni la qualification du verificateur.
Chaque point conserve un statut explicite et une observation.
"""
TEMPLATES = {
    "pemp": {
        "title": "Nacelle / plateforme elevatrice mobile (PEMP)",
        "items": [
            ["structure", "Structure, mat, fleche, bras ou ciseaux"],
            ["stabilisateurs", "Stabilisateurs, calage et appuis"],
            ["roulement", "Chassis et organes de roulement"],
            ["poste", "Poste de conduite, panier et protections contre les chutes"],
            ["commandes", "Commandes au sol et en plateforme, arret d'urgence"],
            ["sauvetage", "Poste de depannage et descente de secours"],
            ["freinage", "Freins, mecanismes et verins"],
            ["hydraulique", "Canalisations hydrauliques et fuites"],
            ["limiteurs", "Limiteurs de course et de charge"],
            ["devers", "Detecteur de devers et maintien a l'horizontale"],
            ["signalisation", "Avertisseurs, signalisation et consignes"],
            ["essais", "Essais de fonctionnement et de charge (si applicables)"],
        ],
    },
    "chariot": {
        "title": "Chariot elevateur",
        "items": [
            ["roulement", "Chassis, pneumatiques et organes de roulement"],
            ["mat", "Mat, guidages, tablier et fourches"],
            ["poste", "Poste de conduite, siege et ceinture"],
            ["visibilite", "Visibilite et avertisseurs"],
            ["commandes", "Commandes et arret d'urgence"],
            ["hydraulique", "Verins, canalisations et transmissions"],
            ["freins", "Freins de translation et immobilisation"],
            ["securites", "Limiteurs, controles de presence et dispositifs de securite"],
            ["charges", "Plaque de capacite et tableau de charge"],
            ["essais", "Essais de fonctionnement et de charge (si applicables)"],
        ],
    },
    "engin": {
        "title": "Engins de chantier (pelle, tractopelle)",
        "items": [
            ["chassis", "Chassis, roulement, chenilles et stabilite"],
            ["structure", "Bras, fleche, chassis et articulations"],
            ["hydraulique", "Verins, circuits et flexibles hydrauliques"],
            ["freins", "Freins, immobilisation et transmission"],
            ["commandes", "Commandes et arret d'urgence"],
            ["poste", "Cabine, acces, protections et visibilite"],
            ["signalisation", "Eclairage, klaxon et avertisseurs"],
            ["securites", "Dispositifs de securite et limiteurs"],
            ["essais", "Essais de fonctionnement (si applicables)"],
        ],
    },
    "hayon": {
        "title": "Hayon elevateur",
        "items": [
            ["fixations", "Chassis porteur, liaisons et fixations"],
            ["plateforme", "Plateforme, bras et charpente"],
            ["hydraulique", "Source d'energie et canalisations"],
            ["commandes", "Poste de conduite et arrets accessibles"],
            ["freins", "Mecanismes, verins et freins"],
            ["securites", "Limiteurs de course et protections"],
            ["affichage", "Capacite, consignes et marquage"],
            ["essais", "Essais en charge (si applicables)"],
        ],
    },
    "levage": {
        "title": "Grue, monte-materiaux et appareil de levage",
        "items": [
            ["assise", "Installation, assise et calage"],
            ["structure", "Mat, fleche, structure et ancrages"],
            ["stabilisateurs", "Stabilisateurs et dispositifs de blocage"],
            ["commandes", "Commandes, arret normal et urgence"],
            ["levage", "Suspentes, cables, poulies, attaches et crochet"],
            ["freins", "Mecanismes, freins et transmission"],
            ["limiteurs", "Limiteurs de course et de charge"],
            ["affichage", "Charges admissibles et consignes"],
            ["essais", "Essais de fonctionnement et de charge (si applicables)"],
        ],
    },
    "echafaudage": {
        "title": "Echafaudage",
        "items": [
            ["appuis", "Surfaces d'appui, semelles et verins"],
            ["ancrages", "Amarrages, ancrages et contreventements"],
            ["structure", "Montants, traverses, longerons et assemblages"],
            ["planchers", "Planchers, trappes et acces"],
            ["protections", "Lisses, sous-lisses et plinthes"],
            ["affichage", "Plaque de l'installateur, capacites et consignes"],
            ["dossier", "Notice de montage et note de calcul"],
        ],
    },
    "pression": {
        "title": "Reservoir et equipement sous pression",
        "items": [
            ["corps", "Etat de l'enveloppe, supports et fixations"],
            ["corrosion", "Corrosion, deformations, etancheite"],
            ["organes", "Robinetterie, connexions et canalisations"],
            ["securites", "Dispositifs de securite et de regulation"],
            ["identification", "Plaque, identification et documentation"],
            ["essais", "Controles fonctionnels applicables"],
        ],
    },
}
CHOICES = [("", "Selectionner un modele")] + [(k, v["title"]) for k, v in TEMPLATES.items()]
VALID_STATES = {"S", "NS", "SO", "NV", "NA"}


def validate_checklist(template_code, checklist):
    if not template_code and not checklist:
        return
    if template_code not in TEMPLATES:
        raise ValueError("Modele de controle inconnu.")
    if not isinstance(checklist, dict):
        raise ValueError("Grille de controle invalide.")
    ids = {x[0] for x in TEMPLATES[template_code]["items"]}
    for key, entry in checklist.items():
        if key not in ids or not isinstance(entry, dict):
            raise ValueError("Point de controle non reconnu.")
        if entry.get("state") not in VALID_STATES:
            raise ValueError("Etat de controle non reconnu.")
        if len(str(entry.get("note", ""))) > 1000:
            raise ValueError("Observation trop longue.")
