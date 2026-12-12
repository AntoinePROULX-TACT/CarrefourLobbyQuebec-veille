"""Réglages lus dans les variables d'environnement (Railway les fournit)."""
import os
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent


def _liste(nom, defaut=""):
    return [x.strip() for x in os.environ.get(nom, defaut).split(",") if x.strip()]


# Source des données : fichier JSON, dossier contenant des JSON, ou URL https.
SOURCE = os.environ.get("SOURCE", str(RACINE / "data" / "exemple"))

# Base de données : Postgres sur Railway, SQLite en local.
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{RACINE / 'veille.db'}")

# Adresse publique de la page web, utilisée dans les liens du courriel.
URL_PUBLIQUE = os.environ.get("URL_PUBLIQUE", "http://localhost:8000").rstrip("/")

# Accès à la page web (laisser vide pour désactiver, en local seulement).
WEB_UTILISATEUR = os.environ.get("WEB_UTILISATEUR", "")
WEB_MOT_DE_PASSE = os.environ.get("WEB_MOT_DE_PASSE", "")

# Envoi du courriel (SMTP Microsoft 365 : smtp.office365.com, port 587).
SMTP_HOTE = os.environ.get("SMTP_HOTE", "")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
SMTP_UTILISATEUR = os.environ.get("SMTP_UTILISATEUR", "")
SMTP_MOT_DE_PASSE = os.environ.get("SMTP_MOT_DE_PASSE", "")
EXPEDITEUR = os.environ.get("EXPEDITEUR", "veille.media@tactconseil.ca")
DESTINATAIRES = _liste("DESTINATAIRES")

# Firmes concurrentes suivies (recherche par fragment du nom, sans égard à la casse).
CONCURRENTS = _liste("CONCURRENTS", "NATIONAL,FAHEY,CATAPULTE")
