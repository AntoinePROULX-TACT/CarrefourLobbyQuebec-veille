"""Mise en forme : courriel (HTML compatible Outlook) et page web interactive."""
from pathlib import Path
from urllib.parse import urlencode

from jinja2 import Environment, FileSystemLoader, select_autoescape

from . import config
from .analyse import firme_courte, nom_court
from .modeles import Synthese
from .themes import NOMS as THEMES

MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
ABR = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juill.", "août", "sept.", "oct.", "nov.", "déc."]
VUES = [("pertinents", "★ Pertinents pour TACT"), ("internes", "Démarches internes"),
        ("firmes", "Firmes-conseils"), ("tous", "Tous")]

env = Environment(loader=FileSystemLoader(Path(__file__).parent / "templates"),
                  autoescape=select_autoescape(["html", "j2"]), trim_blocks=True, lstrip_blocks=True)


def date_fr(d, court=False):
    jour = "1er" if d.day == 1 else str(d.day)
    return f"{jour} {ABR[d.month - 1]}" if court else f"{jour} {MOIS[d.month - 1]} {d.year}"


def lien(date_releve, vue=None, theme=None, base=None):
    params = {k: v for k, v in (("vue", vue), ("theme", theme)) if v}
    return f"{base if base is not None else config.URL_PUBLIQUE}/releve/{date_releve.isoformat()}" + \
        (f"?{urlencode(params)}" if params else "")


def filtrer(mandats, vue, theme):
    tests = {"pertinents": lambda m: m.pertinent, "internes": lambda m: m.interne,
             "firmes": lambda m: not m.interne, "tous": lambda m: True}
    test = tests.get(vue, tests["tous"])
    return [m for m in mandats if test(m) and (not theme or m.theme == theme)]


def _barres(paires):
    haut = max((n for _, n in paires), default=1) or 1
    return [{"nom": nom, "n": n, "pct": max(2, round(n / haut * 100))} for nom, n in paires]


def _contexte(s: Synthese, base=None):
    r = s.releve
    histo = s.historique
    haut = max((n for _, n in histo), default=0)
    return dict(
        s=s, r=r, date_long=date_fr(r.date_releve), date_fr=date_fr, nom_court=nom_court, firme_courte=firme_courte,
        themes=_barres(s.themes), institutions=_barres(s.institutions),
        histo=[{"d": d, "n": n, "h": round(n / haut * 60) if haut else 0} for d, n in histo],
        histo_utile=sum(1 for _, n in histo if n) >= 7,  # au moins une semaine de relevés
        lien=lambda **kw: lien(r.date_releve, base=base, **kw), base=config.URL_PUBLIQUE if base is None else base,
        vues=VUES,
    )


def courriel_html(s: Synthese) -> str:
    ctx = _contexte(s)
    ctx["pertinents"] = [m for m in s.releve.nouveaux if m.pertinent]
    ctx["maj"] = [m for m in s.releve.mises_a_jour if m.pertinent]
    return env.get_template("courriel.html.j2").render(**ctx)


def page_html(s: Synthese, vue="pertinents", theme=None, dates=()) -> str:
    vue = vue if vue in dict(VUES) else "pertinents"
    theme = theme if theme in THEMES else None
    ctx = _contexte(s, base="")
    ctx.update(vue=vue, theme=theme, dates=dates, theme_noms=[t for t, _ in s.themes],
               lignes=filtrer(s.releve.nouveaux, vue, theme),
               maj=filtrer(s.releve.mises_a_jour, "tous", theme))
    return env.get_template("page.html.j2").render(**ctx)
