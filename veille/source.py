"""Lecture d'un relevé. Accepte un fichier JSON, un dossier (le plus récent) ou une URL https.

Le format attendu est celui de data/exemple/releve_2026-12-12.json. Les champs de l'export
CLQ_AAAA-MM-JJ.json pourront être branchés dans ALIAS une fois leur nom connu.
"""
import json
import urllib.request
from datetime import date
from pathlib import Path

from .modeles import Mandat, Releve
from .themes import classer

# Noms possibles d'un même champ (à compléter avec ceux de l'export réel).
ALIAS = {
    "type": ["type", "type_publication"],
    "date_publication": ["date_publication", "publication", "date"],
    "client": ["client", "organisation", "client_ou_organisation"],
    "firme": ["firme", "firme_conseil"],
    "lobbyistes": ["lobbyistes", "lobbyiste"],
    "objet": ["objet", "sujet"],
    "resume": ["resume", "résumé", "description"],
    "institutions": ["institutions", "institutions_visees", "institutions_publiques_visees"],
    "numero": ["numero", "mandat", "numero_mandat"],
    "url": ["url", "lien"],
    "pertinent": ["pertinent", "pertinent_tact", "etoile"],
}


def _champ(brut, nom, defaut=None):
    for cle in ALIAS[nom]:
        if cle in brut and brut[cle] not in (None, ""):
            return brut[cle]
    return defaut


def _mandat(brut) -> Mandat:
    firme = _champ(brut, "firme")
    if isinstance(firme, str) and firme.strip().lower() in ("interne", "aucune"):
        firme = None
    inst = _champ(brut, "institutions", "")
    if isinstance(inst, list):
        inst = ", ".join(inst)
    m = Mandat(
        type=_champ(brut, "type", "nouveau"),
        date_publication=date.fromisoformat(str(_champ(brut, "date_publication"))[:10]),
        client=_champ(brut, "client", ""),
        firme=firme,
        lobbyistes=_champ(brut, "lobbyistes", ""),
        objet=_champ(brut, "objet", ""),
        resume=_champ(brut, "resume", ""),
        institutions=inst,
        numero=str(_champ(brut, "numero", "")),
        url=_champ(brut, "url", ""),
        pertinent=bool(_champ(brut, "pertinent", False)),
    )
    m.theme = brut.get("theme") or classer(m)
    return m


def _lire_texte(source: str) -> str:
    if source.startswith(("http://", "https://")):
        with urllib.request.urlopen(source, timeout=60) as rep:
            return rep.read().decode("utf-8")
    chemin = Path(source)
    if chemin.is_dir():
        fichiers = sorted(chemin.glob("*.json"))
        if not fichiers:
            raise FileNotFoundError(f"Aucun fichier JSON dans {chemin}")
        chemin = fichiers[-1]
    return chemin.read_text(encoding="utf-8")


def charger(source: str) -> Releve:
    doc = json.loads(_lire_texte(source))
    if isinstance(doc, list):  # export brut : une liste de mandats
        doc = {"mandats": doc}
    mandats = [_mandat(b) for b in doc["mandats"]]
    date_releve = doc.get("date_releve") or max(m.date_publication for m in mandats).isoformat()
    return Releve(
        date_releve=date.fromisoformat(date_releve),
        mandats=mandats,
        note_couverture=doc.get("note_couverture", ""),
        source=doc.get("source", ""),
    )
