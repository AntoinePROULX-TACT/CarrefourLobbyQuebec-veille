"""Envoi du courriel par SMTP. Sans SMTP_HOTE, le courriel est seulement écrit dans sortie/."""
import logging
import smtplib
from email.message import EmailMessage
from pathlib import Path

from . import config

log = logging.getLogger(__name__)


def envoyer(sujet: str, html: str, texte: str) -> str:
    if not config.SMTP_HOTE or not config.DESTINATAIRES:
        sortie = config.RACINE / "sortie"
        sortie.mkdir(exist_ok=True)
        chemin = sortie / f"{sujet.replace(' ', '_').replace('/', '-')}.html"
        chemin.write_text(html, encoding="utf-8")
        log.warning("SMTP_HOTE ou DESTINATAIRES absent : courriel écrit dans %s, rien n'a été envoyé.", chemin)
        return f"apercu:{chemin}"

    msg = EmailMessage()
    msg["Subject"] = sujet
    msg["From"] = config.EXPEDITEUR
    msg["To"] = ", ".join(config.DESTINATAIRES)
    msg.set_content(texte)
    msg.add_alternative(html, subtype="html")
    with smtplib.SMTP(config.SMTP_HOTE, config.SMTP_PORT, timeout=60) as smtp:
        smtp.starttls()
        if config.SMTP_UTILISATEUR:
            smtp.login(config.SMTP_UTILISATEUR, config.SMTP_MOT_DE_PASSE)
        smtp.send_message(msg)
    log.info("Courriel envoyé à %d destinataires.", len(config.DESTINATAIRES))
    return "envoye"


def version_texte(synthese, lien_page: str) -> str:
    """Version texte brut, pour les logiciels qui n'affichent pas le HTML."""
    import re
    lignes = [f"Veille lobbyisme - relevé du {synthese.releve.date_releve.isoformat()}", ""]
    lignes += [re.sub(r"<[^>]+>", "", l) for l in synthese.essentiel] + ["", "Dossiers à retenir :"]
    lignes += [f"{i}. [{d.etiquette}] {d.titre} : {d.texte}" for i, d in enumerate(synthese.dossiers, 1)]
    lignes += ["", f"Relevé complet : {lien_page}"]
    return "\n".join(lignes)
