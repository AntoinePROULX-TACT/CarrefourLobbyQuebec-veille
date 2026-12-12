"""Ligne de commande.

  python -m veille envoyer    importe le relevé, l'enregistre et envoie le courriel (tâche planifiée)
  python -m veille apercu     écrit le courriel dans sortie/ sans l'envoyer
  python -m veille importer   importe et enregistre le relevé seulement
"""
import argparse
import logging
import sys

from . import config, stockage
from .analyse import synthese
from .envoi import envoyer, version_texte
from .rendu import courriel_html, date_fr, lien
from .source import charger

log = logging.getLogger("veille")


def importer():
    r = charger(config.SOURCE)
    stockage.enregistrer(r)
    log.info("Relevé du %s importé : %d nouveaux mandats, %d mises à jour.",
             r.date_releve, len(r.nouveaux), len(r.mises_a_jour))
    return r


def main(argv=None):
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    p = argparse.ArgumentParser(prog="veille")
    p.add_argument("action", choices=["envoyer", "apercu", "importer"])
    p.add_argument("--forcer", action="store_true", help="renvoyer même si le relevé a déjà été envoyé")
    args = p.parse_args(argv)

    r = importer()
    if args.action == "importer":
        return 0
    if args.action == "envoyer" and stockage.deja_envoye(r.date_releve) and not args.forcer:
        log.info("Le relevé du %s a déjà été envoyé : rien à faire.", r.date_releve)
        return 0

    s = synthese(r, stockage.historique(r.date_releve))
    sujet = f"Veille lobbyisme - Carrefour Lobby Québec - {date_fr(r.date_releve)}"
    html = courriel_html(s)
    if args.action == "apercu":
        sortie = config.RACINE / "sortie"
        sortie.mkdir(exist_ok=True)
        (sortie / f"courriel_{r.date_releve.isoformat()}.html").write_text(html, encoding="utf-8")
        log.info("Aperçu écrit dans sortie/courriel_%s.html", r.date_releve.isoformat())
        return 0

    resultat = envoyer(sujet, html, version_texte(s, lien(r.date_releve)))
    if resultat == "envoye":
        stockage.marquer_envoye(r.date_releve)
    return 0


if __name__ == "__main__":
    sys.exit(main())
