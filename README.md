# Veille Carrefour Lobby Québec

Relevé automatisé des mandats inscrits au registre des lobbyistes (Carrefour Lobby Québec), pour suivre les tendances, la concurrence et les occasions d'affaires de TACT.

- **Courriel** quotidien au gabarit TACT, compatible Outlook : l'essentiel, les 5 dossiers à retenir, les graphiques, les mandats pertinents.
- **Page web** du relevé : les mêmes informations, avec les filtres (thème, démarches internes, firmes-conseils, ★). Les boutons du courriel ouvrent cette page déjà filtrée.
- **Historique** dans Postgres, pour la courbe des 30 derniers jours et les relevés précédents.
- **Exports** CSV et JSON de chaque relevé.

## Fonctionnement

```
source (JSON) → python -m veille envoyer → base de données → courriel
                                                           → page web (/releve/AAAA-MM-JJ?vue=internes&theme=…)
```

| Fichier | Rôle |
|---|---|
| `veille/source.py` | Lecture du relevé (fichier, dossier ou URL). Les noms de champs de l'export réel se branchent dans `ALIAS`. |
| `veille/themes.py` | Classement par thème, par mots-clés. |
| `veille/analyse.py` | Indicateurs, institutions, concurrents, dossiers à retenir. |
| `veille/stockage.py` | Base de données. |
| `veille/rendu.py`, `veille/templates/` | Courriel et page web. |
| `veille/envoi.py` | Envoi SMTP. |
| `veille/web.py` | Page web, exports, accès protégé par mot de passe. |

### Règle des 5 dossiers à retenir

Par organisation : 3 points par nouveau mandat ★, 2 si la démarche est interne, 3 si une firme concurrente la représente. Les mises à jour ★ valent 1 point. Étiquettes : **Concurrent**, **Occasion** (démarche interne) ou **À suivre**.

## En local

```bash
pip install -r requirements-dev.txt
python -m veille apercu          # écrit sortie/courriel_AAAA-MM-JJ.html
uvicorn veille.web:app --reload  # http://localhost:8000
pytest
```

## Déploiement sur Railway

Un projet, trois services :

1. **Postgres** (base de données Railway).
2. **web** : ce dépôt, fichier de configuration `railway/web.json`. Générer un domaine public.
3. **cron** : ce dépôt, fichier de configuration `railway/cron.json` (lundi au vendredi à 12 h 30 UTC, soit 7 h 30 l'hiver et 8 h 30 l'été à Montréal).

Variables (sur web et cron) :

| Variable | Exemple |
|---|---|
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` |
| `SOURCE` | URL ou chemin du relevé JSON du jour |
| `URL_PUBLIQUE` | `https://veille-lobby.up.railway.app` |
| `WEB_UTILISATEUR`, `WEB_MOT_DE_PASSE` | accès à la page web |
| `CONCURRENTS` | `NATIONAL,FAHEY,CATAPULTE` |
| `SMTP_HOTE`, `SMTP_PORT`, `SMTP_UTILISATEUR`, `SMTP_MOT_DE_PASSE` | `smtp.office365.com`, `587`, … (cron seulement) |
| `EXPEDITEUR`, `DESTINATAIRES` | `veille.media@tactconseil.ca`, liste séparée par des virgules (cron seulement) |

Sans `SMTP_HOTE` ou `DESTINATAIRES`, rien n'est envoyé : le courriel est seulement écrit dans `sortie/`.

## À brancher

- **Source réelle** : `data/exemple/` contient le relevé du 12 décembre 2026 comme exemple. Le format de l'export `CLQ_AAAA-MM-JJ.json` reste à confirmer.
- **Envoi** : accès SMTP Microsoft 365 pour l'adresse d'expédition, à obtenir des TI.
