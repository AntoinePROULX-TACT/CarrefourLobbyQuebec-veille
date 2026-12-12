"""Page web du relevé : filtres par lien (aucun JavaScript), exports CSV et JSON."""
import csv
import io
import secrets
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import date
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles

from . import config, stockage
from .analyse import synthese
from .rendu import page_html
from .source import charger



@asynccontextmanager
async def demarrage(_app):
    """Base vide au premier démarrage : on importe la source pour avoir quelque chose à afficher."""
    if not stockage.dates_disponibles(1):
        try:
            stockage.enregistrer(charger(config.SOURCE))
        except Exception as e:  # la page affichera simplement « aucun relevé »
            print(f"Import initial impossible : {e}")
    yield


app = FastAPI(title="Veille Carrefour Lobby Québec", docs_url=None, redoc_url=None, lifespan=demarrage)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")
_basic = HTTPBasic(auto_error=False)


def acces(cred: HTTPBasicCredentials | None = Depends(_basic)):
    if not config.WEB_MOT_DE_PASSE:
        return
    ok = cred is not None and secrets.compare_digest(cred.username, config.WEB_UTILISATEUR) \
        and secrets.compare_digest(cred.password, config.WEB_MOT_DE_PASSE)
    if not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, headers={"WWW-Authenticate": 'Basic realm="Veille"'})


def _releve(jour: str | None):
    try:
        d = date.fromisoformat(jour) if jour else None
    except ValueError:
        raise HTTPException(404, "Date invalide")
    r = stockage.lire(d)
    if r is None:
        raise HTTPException(404, "Aucun relevé pour cette date")
    return r


@app.get("/sante")
def sante():
    return {"ok": True}


@app.get("/", dependencies=[Depends(acces)])
def accueil():
    dates = stockage.dates_disponibles(1)
    if not dates:
        return HTMLResponse("<p>Aucun relevé encore enregistré.</p>")
    return RedirectResponse(f"/releve/{dates[0].isoformat()}")


@app.get("/releve/{jour}", response_class=HTMLResponse, dependencies=[Depends(acces)])
def releve(jour: str, vue: str = "pertinents", theme: str | None = None):
    r = _releve(jour)
    s = synthese(r, stockage.historique(r.date_releve))
    return page_html(s, vue=vue, theme=theme, dates=stockage.dates_disponibles())


@app.get("/export/{jour}.json", dependencies=[Depends(acces)])
def export_json(jour: str):
    return Response(stockage.exporter_json(_releve(jour)), media_type="application/json")


@app.get("/export/{jour}.csv", dependencies=[Depends(acces)])
def export_csv(jour: str):
    r = _releve(jour)
    tampon = io.StringIO()
    champs = list(asdict(r.mandats[0]).keys()) if r.mandats else []
    w = csv.DictWriter(tampon, fieldnames=champs)
    w.writeheader()
    for m in r.mandats:
        w.writerow(asdict(m))
    return Response("﻿" + tampon.getvalue(), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="CLQ_{jour}.csv"'})
