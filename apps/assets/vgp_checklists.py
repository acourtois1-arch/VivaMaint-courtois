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
    "grue_tour": {
        "title": "Grue a tour a montage automatise - controle detaille",
        "dual_state": True,
        "items": [
            ["installation_obstacles", "Obstacles fixes et zone d'installation", "Installation"],
            ["installation_lignes", "Lignes electriques aeriennes", "Installation"],
            ["installation_fouilles", "Fouilles ou talus a proximite", "Installation"],
            ["installation_vent", "Dispositions hors service face au vent", "Installation"],
            ["supports_assise", "Assise, calage et reaction aux appuis", "Chemin de roulement et supports"],
            ["supports_voie", "Voie de roulement, fixations et niveau", "Chemin de roulement et supports"],
            ["supports_ancrages", "Ancrages, amarrages et haubanages", "Chemin de roulement et supports"],
            ["supports_terre", "Mise a la terre", "Chemin de roulement et supports"],
            ["acces_conduite", "Acces au poste de conduite", "Acces"],
            ["acces_entretien", "Acces pour entretien et verification", "Acces"],
            ["charpente_chassis", "Chassis et assemblages", "Structure"],
            ["charpente_stabilisateurs", "Stabilisateurs et calage", "Structure"],
            ["charpente_mat", "Mats, fleche et contre-fleche", "Structure"],
            ["charpente_lests", "Lests et plaques de derive", "Structure"],
            ["charpente_verrouillage", "Dispositifs de blocage en position route", "Structure"],
            ["energie_coupure", "Dispositif de separation generale", "Energie"],
            ["energie_cables", "Equipements, canalisations et protection electrique", "Energie"],
            ["energie_enrouleur", "Enrouleur d'alimentation", "Energie"],
            ["eclairage_travail", "Eclairage de la zone de travail", "Eclairage"],
            ["eclairage_entretien", "Eclairage des zones de maintenance", "Eclairage"],
            ["poste_fixation", "Poste de conduite, fixations et plancher", "Poste de conduite"],
            ["poste_protection", "Protection contre les chutes", "Poste de conduite"],
            ["poste_visibilite", "Visibilite et eclairage", "Poste de conduite"],
            ["commandes_marche", "Mise en marche, arret normal et selecteurs", "Commandes"],
            ["commandes_neutre", "Retour au point neutre", "Commandes"],
            ["commandes_urgence", "Arrets d'urgence accessibles", "Commandes"],
            ["commandes_avertisseurs", "Avertisseurs, indicateurs", "Commandes"],
            ["suspentes_cables", "Cables ou chaines de levage", "Suspentes et prehension"],
            ["suspentes_attaches", "Attaches des suspentes", "Suspentes et prehension"],
            ["suspentes_poulies", "Tambours, poulies, moufles", "Suspentes et prehension"],
            ["suspentes_crochet", "Crochets et linguets", "Suspentes et prehension"],
            ["mecanique_reducteurs", "Groupes moto-reducteurs et transmissions", "Mecanismes"],
            ["mecanique_freins", "Freins du levage et des mouvements horizontaux", "Mecanismes"],
            ["mecanique_vitesse", "Limitation de vitesse et immobilisation hors service", "Mecanismes"],
            ["mecanique_protections", "Protections des organes mobiles", "Mecanismes"],
            ["securite_course", "Limiteurs de course haute et hors course", "Securites"],
            ["securite_charge", "Limiteur de charge et capacite", "Securites"],
            ["securite_moment", "Limiteur de moment", "Securites"],
            ["securite_girouette", "Mise en girouette", "Securites"],
            ["securite_interference", "Zones interdites et interferences entre grues", "Securites"],
            ["prescriptions_charges", "Tableau des charges et capacite affichee", "Prescriptions"],
            ["prescriptions_notice", "Consignes de securite et notice d'instructions", "Prescriptions"],
            ["prescriptions_conformite", "Identification, marquage et documents de conformite", "Prescriptions"],
            ["essais_fonctionnement", "Essais des mouvements et des dispositifs de securite", "Essais"],
            ["essais_charge", "Essais en charge selon mission et conditions", "Essais"],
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
    template = TEMPLATES[template_code]
    ids = {x[0] for x in template["items"]}
    for key, entry in checklist.items():
        if key not in ids or not isinstance(entry, dict):
            raise ValueError("Point de controle non reconnu.")
        if entry.get("state") not in VALID_STATES:
            raise ValueError("Etat de controle non reconnu.")
        if template.get("dual_state") and entry.get("test_state") not in VALID_STATES:
            raise ValueError("Resultat de l'essai manquant ou invalide.")
        if entry.get("test_state") and entry["test_state"] not in VALID_STATES:
            raise ValueError("Resultat de l'essai invalide.")
        if len(str(entry.get("note", ""))) > 1000:
            raise ValueError("Observation trop longue.")
        if template.get("dual_state") and (
                entry.get("state") in {"NS", "NV"} or entry.get("test_state") in {"NS", "NV"}
        ) and not str(entry.get("note", "")).strip():
            raise ValueError("Observation obligatoire pour tout examen ou essai NS/NV.")
