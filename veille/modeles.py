from dataclasses import dataclass, field
from datetime import date


@dataclass
class Mandat:
    type: str  # "nouveau" ou "mise_a_jour"
    date_publication: date
    client: str
    firme: str | None  # None : démarche interne (lobbyisme d'entreprise ou d'organisation)
    lobbyistes: str
    objet: str
    resume: str
    institutions: str
    numero: str
    url: str
    pertinent: bool = False
    theme: str = ""

    @property
    def interne(self) -> bool:
        return not self.firme


@dataclass
class Releve:
    date_releve: date
    mandats: list[Mandat]
    note_couverture: str = ""
    source: str = ""

    @property
    def nouveaux(self) -> list[Mandat]:
        return [m for m in self.mandats if m.type == "nouveau"]

    @property
    def mises_a_jour(self) -> list[Mandat]:
        return [m for m in self.mandats if m.type == "mise_a_jour"]


@dataclass
class Dossier:
    titre: str
    texte: str
    etiquette: str  # Occasion, Concurrent ou À suivre
    url: str = ""


@dataclass
class Synthese:
    releve: Releve
    essentiel: list[str]
    dossiers: list[Dossier]
    themes: list[tuple[str, int]]
    institutions: list[tuple[str, int]]
    nb_internes: int
    nb_firmes: int
    nb_pertinents: int
    firmes_actives: list[tuple[str, str]]
    historique: list[tuple[date, int]] = field(default_factory=list)
