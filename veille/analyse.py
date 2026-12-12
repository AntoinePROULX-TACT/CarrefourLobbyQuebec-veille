"""Calculs du relevé : indicateurs, thèmes, institutions, dossiers à retenir."""
import re
from collections import Counter, OrderedDict

from markupsafe import escape

from . import config
from .modeles import Dossier, Releve, Synthese

# Noms d'institutions qui contiennent eux-mêmes des virgules.
COMPOSES = [
    "Développement économique, Innovation et Énergie",
    "Économie, Innovation et Énergie",
    "Travail, Emploi et Solidarité sociale",
    "Culture, Patrimoine, Communications et Langue française",
    "Environnement, Lutte contre les changements climatiques, Faune et Parcs",
]
# Regroupement de variantes d'un même nom.
ALIAS_INSTITUTIONS = {
    "Développement économique, Innovation et Énergie": "Développement économique",
    "Économie, Innovation et Énergie": "Développement économique",
    "Conseil exécutif et son secrétariat": "Conseil exécutif",
}
# Noms longs fréquents remplacés par leur forme usuelle (à compléter au besoin).
SIGLES = {
    "La Fédération des Chambres de Commerce du Québec": "FCCQ",
    "Association des Constructeurs de Routes et Grands Travaux du Québec": "ACRGTQ",
    "La Compagnie d'Assurance-Vie Manufacturers": "Manuvie",
    "La Compagnie d’Assurance-Vie Manufacturers": "Manuvie",
    "Divertissements Ubisoft Nova": "Ubisoft",
    "Ordre des Ingénieurs du Québec": "Ordre des ingénieurs",
}
PETITS_MOTS = {"de", "des", "du", "la", "le", "les", "et", "d", "l", "en", "à", "au", "aux"}


def institutions(texte: str) -> list[str]:
    jetons = {}
    for i, nom in enumerate(COMPOSES):
        if nom in texte:
            texte = texte.replace(nom, f"@{i}@")
            jetons[f"@{i}@"] = nom
    resultat = []
    for morceau in (x.strip() for x in texte.split(",")):
        morceau = jetons.get(morceau, morceau)
        if not morceau or re.search(r"fichiers|liste intégrale|\d+ (cibles|institutions)", morceau):
            continue
        resultat.append(ALIAS_INSTITUTIONS.get(morceau, morceau))
    return list(OrderedDict.fromkeys(resultat))


def nom_court(nom: str) -> str:
    sigle = re.search(r"\(([A-Z]{2,})\)", nom)
    if sigle:
        return sigle.group(1)
    nom = re.sub(r"[\s,]+(inc\.?|ltée|ltee|limitée|corp\.?|s\.e\.c\.?)$", "", nom.strip(), flags=re.I)
    if nom.isupper():
        mots = re.split(r"(\s+|-|'|\u2019)", nom.lower())
        nom = "".join(m.upper() if re.fullmatch(r"(\w\.){2,}\w?\.?", m) else
                      m if (m in PETITS_MOTS and i) else m[:1].upper() + m[1:] for i, m in enumerate(mots))
    return SIGLES.get(nom, nom)


def firme_courte(firme: str | None) -> str:
    return concurrent(firme) or nom_court(firme or "")


def concurrent(firme: str | None) -> str | None:
    if not firme:
        return None
    for nom in config.CONCURRENTS:
        if nom.upper() in firme.upper():
            return nom
    return None


def _dossiers(releve: Releve) -> list[Dossier]:
    groupes = OrderedDict()
    for m in releve.nouveaux:
        groupes.setdefault(m.client, []).append(m)
    candidats = []
    for client, ms in groupes.items():
        nb_pert = sum(m.pertinent for m in ms)
        conc = next((c for c in (concurrent(m.firme) for m in ms) if c), None)
        interne = all(m.interne for m in ms)
        if not nb_pert and not conc:
            continue
        score = 3 * nb_pert + (2 if interne else 0) + (3 if conc else 0)
        court, m0 = nom_court(client), ms[0]
        if conc:
            d = Dossier(f"{conc} représente {court}", f"{m0.objet}. {m0.resume}", "Concurrent", m0.url)
        elif len(ms) > 1:
            objets = " et ".join(m.objet.lower() for m in ms)
            d = Dossier(f"{court} : {len(ms)} nouveaux mandats", f"{objets[:1].upper()}{objets[1:]}"
                        + (", menés à l'interne." if interne else "."), "Occasion" if interne else "À suivre", m0.url)
        else:
            d = Dossier(f"{court} : {m0.objet.lower()}", m0.resume, "Occasion" if interne else "À suivre", m0.url)
        candidats.append((score, d))
    for m in releve.mises_a_jour:
        if m.pertinent:
            candidats.append((1, Dossier(f"{nom_court(m.client)} : {m.objet.lower()}",
                                         f"Mise à jour. {m.resume}", "À suivre", m.url)))
    candidats.sort(key=lambda x: -x[0])  # tri stable : l'ordre du relevé départage les égalités
    return [d for _, d in candidats[:5]]


def synthese(releve: Releve, historique=None) -> Synthese:
    nouveaux = releve.nouveaux
    nb_internes = sum(m.interne for m in nouveaux)
    themes = Counter(m.theme for m in nouveaux).most_common()
    inst = Counter(i for m in nouveaux for i in institutions(m.institutions)).most_common(5)

    firmes = OrderedDict()
    for m in nouveaux:
        if m.firme:
            nom = concurrent(m.firme) or nom_court(m.firme)
            firmes.setdefault(nom, []).append(nom_court(m.client))
    firmes_actives = sorted(((f, ", ".join(c)) for f, c in firmes.items()), key=lambda x: concurrent(x[0]) is None)

    essentiel = [f"<b>{len(nouveaux)} nouveaux mandats, dont {nb_internes} menés à l'interne</b>, "
                 "sans firme-conseil : autant de portes d'entrée pour TACT."]
    conc = [m for m in nouveaux if concurrent(m.firme)]
    if conc:
        essentiel.append("<b>" + " ; ".join(f"{escape(concurrent(m.firme))} représente {escape(nom_court(m.client))}"
                                            for m in conc)
                         + "</b> (" + " ; ".join(str(escape(m.objet.lower())) for m in conc) + ").")
    else:
        essentiel.append("Aucun nouveau mandat des firmes concurrentes suivies.")
    if len(themes) >= 2:
        essentiel.append(f"<b>Thèmes dominants : {escape(themes[0][0].lower())} ({themes[0][1]}) "
                         f"et {escape(themes[1][0].lower())} ({themes[1][1]})</b>.")

    return Synthese(
        releve=releve, essentiel=essentiel, dossiers=_dossiers(releve), themes=themes, institutions=inst,
        nb_internes=nb_internes, nb_firmes=len(nouveaux) - nb_internes,
        nb_pertinents=sum(m.pertinent for m in nouveaux), firmes_actives=firmes_actives,
        historique=historique or [],
    )
