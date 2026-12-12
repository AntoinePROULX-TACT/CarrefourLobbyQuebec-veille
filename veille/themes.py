"""Classement des mandats par thème, à partir de mots-clés. Le premier thème qui correspond l'emporte."""
import unicodedata

THEMES = [
    ("Urbanisme municipal", ["dérogation", "usage conditionnel", "zonage", "lotissement", "site industriel",
                             "villégiature", "réglementaire municipale", "urbanisme", "zone agricole"]),
    ("Marchés publics", ["contrats publics", "appel d'offres", "appel d'intérêt", "catalogue", "infonuagique"]),
    ("Travail", ["cnesst", "convention collective", "chantiers", "main-d'oeuvre", "main-d'œuvre"]),
    ("Ressources naturelles", ["forest", "forêt", "bois", "minier", "ligneux", "mines"]),
    ("Culture", ["découvrabilité", "culture", "contenus"]),
    ("Santé", ["santé", "médec", "hôpital", "soins"]),
    ("Économie et fiscalité", ["tarifs douaniers", "investissement", "fiscal", "détaxation", "impôt", "taxe",
                               "conseillers financiers", "fonds", "commerce", "industriel", "manufactur"]),
    ("Énergie", ["énergi", "hydro-québec", "électricité"]),
    ("Transports", ["transport", "covoiturage", "véhicule"]),
]
AUTRE = "Autres"
NOMS = [t for t, _ in THEMES] + [AUTRE]


def _norm(texte: str) -> str:
    texte = unicodedata.normalize("NFC", texte or "").lower()
    return texte.replace("’", "'")


def classer(mandat) -> str:
    texte = _norm(" ".join([mandat.objet, mandat.resume, mandat.institutions]))
    for theme, mots in THEMES:
        if any(_norm(mot) in texte for mot in mots):
            return theme
    return AUTRE
