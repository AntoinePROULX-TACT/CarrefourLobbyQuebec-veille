"""Conservation des relevés (Postgres sur Railway, SQLite en local) pour les tendances et la page web."""
import json
from dataclasses import asdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import (Boolean, Column, Date, DateTime, Integer, MetaData, String, Table, Text, create_engine,
                        delete, func, select)

from . import config
from .modeles import Mandat, Releve

meta = MetaData()

releves = Table(
    "releves", meta,
    Column("date_releve", Date, primary_key=True),
    Column("note_couverture", Text, default=""),
    Column("source", Text, default=""),
    Column("envoye_le", DateTime(timezone=True), nullable=True),
)

mandats = Table(
    "mandats", meta,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("date_releve", Date, index=True),
    Column("type", String(20)),
    Column("date_publication", Date, index=True),
    Column("client", Text), Column("firme", Text, nullable=True), Column("lobbyistes", Text),
    Column("objet", Text), Column("resume", Text), Column("institutions", Text),
    Column("numero", String(40)), Column("url", Text),
    Column("pertinent", Boolean, default=False), Column("theme", String(60)),
)


def _url(url: str) -> str:
    return url.replace("postgres://", "postgresql+psycopg://", 1).replace("postgresql://", "postgresql+psycopg://", 1)


_moteur = None


def moteur():
    global _moteur
    if _moteur is None:
        _moteur = create_engine(_url(config.DATABASE_URL), pool_pre_ping=True)
        meta.create_all(_moteur)
    return _moteur


def enregistrer(releve: Releve) -> None:
    """Remplace le relevé du même jour s'il existe déjà (l'envoi déjà fait est conservé)."""
    with moteur().begin() as cx:
        deja = cx.execute(select(releves.c.envoye_le).where(releves.c.date_releve == releve.date_releve)).first()
        cx.execute(delete(mandats).where(mandats.c.date_releve == releve.date_releve))
        cx.execute(delete(releves).where(releves.c.date_releve == releve.date_releve))
        cx.execute(releves.insert().values(date_releve=releve.date_releve, note_couverture=releve.note_couverture,
                                           source=releve.source, envoye_le=deja[0] if deja else None))
        if releve.mandats:
            cx.execute(mandats.insert(), [dict(asdict(m), date_releve=releve.date_releve) for m in releve.mandats])


def lire(date_releve: date | None = None) -> Releve | None:
    with moteur().connect() as cx:
        if date_releve is None:
            date_releve = cx.execute(select(func.max(releves.c.date_releve))).scalar()
            if date_releve is None:
                return None
        r = cx.execute(select(releves).where(releves.c.date_releve == date_releve)).first()
        if r is None:
            return None
        lignes = cx.execute(select(mandats).where(mandats.c.date_releve == date_releve).order_by(mandats.c.id)).all()
    champs = [c.name for c in mandats.columns if c.name not in ("id", "date_releve")]
    return Releve(date_releve=r.date_releve, note_couverture=r.note_couverture or "", source=r.source or "",
                  mandats=[Mandat(**{c: getattr(l, c) for c in champs}) for l in lignes])


def dates_disponibles(limite=60) -> list[date]:
    with moteur().connect() as cx:
        return [d for (d,) in cx.execute(select(releves.c.date_releve).order_by(releves.c.date_releve.desc()).limit(limite))]


def historique(jusqua: date, jours=30) -> list[tuple[date, int]]:
    """Nouveaux mandats par date de publication, sur les `jours` derniers jours (sans doublon de numéro)."""
    debut = jusqua - timedelta(days=jours - 1)
    with moteur().connect() as cx:
        lignes = cx.execute(
            select(mandats.c.date_publication, func.count(func.distinct(mandats.c.numero)))
            .where(mandats.c.type == "nouveau", mandats.c.date_publication.between(debut, jusqua))
            .group_by(mandats.c.date_publication)).all()
    parjour = {d: n for d, n in lignes}
    return [(debut + timedelta(days=i), parjour.get(debut + timedelta(days=i), 0)) for i in range(jours)]


def deja_envoye(date_releve: date) -> bool:
    with moteur().connect() as cx:
        return cx.execute(select(releves.c.envoye_le).where(releves.c.date_releve == date_releve)).scalar() is not None


def marquer_envoye(date_releve: date) -> None:
    with moteur().begin() as cx:
        cx.execute(releves.update().where(releves.c.date_releve == date_releve)
                   .values(envoye_le=datetime.now(timezone.utc)))


def exporter_json(releve: Releve) -> str:
    return json.dumps({"date_releve": releve.date_releve.isoformat(), "mandats": [
        {**asdict(m), "date_publication": m.date_publication.isoformat()} for m in releve.mandats]},
        ensure_ascii=False, indent=2)
