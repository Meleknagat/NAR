"""Chargement et nettoyage du jeu de données « Algerian Forest Fires » (UCI).

Le fichier d'origine empile deux tableaux (Béjaïa puis Sidi Bel-Abbès), chacun
précédé d'une ligne de titre et d'une ligne d'en-tête. Les noms de colonnes et
les classes contiennent des espaces parasites, et une ligne a perdu une virgule
(« 14.6 9 » au lieu de « 14.6,9 »). Ce module lit le fichier ligne par ligne,
ajoute la région, répare ce qui peut l'être et signale le reste.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "algerian_forest_fires.csv"
CLEAN_PATH = ROOT / "data" / "processed" / "forest_fires_clean.csv"

# Les 4 mesures qu'un boîtier de terrain peut relever.
BASE_FEATURES = ["Temperature", "RH", "Ws", "Rain"]
# Les 6 composantes du système canadien Fire Weather Index (calculées à partir de l'historique météo).
FWI_FEATURES = ["FFMC", "DMC", "DC", "ISI", "BUI", "FWI"]
ALL_FEATURES = BASE_FEATURES + FWI_FEATURES

SCENARIOS = {"A": ALL_FEATURES, "B": BASE_FEATURES}
SCENARIO_NAMES = {
    "A": "A « complet » (4 mesures + 6 indices FWI)",
    "B": "B « capteur » (4 mesures seulement)",
}

LABELS = {
    "Temperature": "Température (°C)",
    "RH": "Humidité relative (%)",
    "Ws": "Vent (km/h)",
    "Rain": "Pluie (mm)",
    "FFMC": "FFMC",
    "DMC": "DMC",
    "DC": "DC",
    "ISI": "ISI",
    "BUI": "BUI",
    "FWI": "FWI",
}

REGIONS = {"bejaia": "Béjaïa", "sidi": "Sidi Bel-Abbès"}
_COLUMNS = ["day", "month", "year", *ALL_FEATURES, "Classes"]
_TWO_NUMBERS = re.compile(r"^(\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)$")


@dataclass
class LoadReport:
    """Ce qui s'est passé pendant le chargement (affiché par run_experiments.py)."""

    rows_read: int = 0
    rows_kept: int = 0
    repaired: list[str] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)


def _region_of(text: str) -> str | None:
    low = text.lower()
    if "region" not in low:
        return None
    for key, name in REGIONS.items():
        if key in low:
            return name
    return None


def _repair_missing_comma(cells: list[str]) -> list[str] | None:
    """Une ligne à 13 champs dont un contient « nombre espace nombre » : on le coupe en deux."""
    if len(cells) != len(_COLUMNS) - 1:
        return None
    hits = [i for i, c in enumerate(cells) if _TWO_NUMBERS.match(c)]
    if len(hits) != 1:
        return None
    i = hits[0]
    first, second = _TWO_NUMBERS.match(cells[i]).groups()
    return cells[:i] + [first, second] + cells[i + 1 :]


def load_raw(path: Path = RAW_PATH) -> tuple[pd.DataFrame, LoadReport]:
    """Lit le CSV brut de l'UCI et renvoie un tableau propre et un rapport."""
    if not Path(path).exists():
        raise FileNotFoundError(
            f"{path} introuvable. Lancez d'abord : python scripts/download_data.py"
        )

    report = LoadReport()
    records = []
    region = None
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        for lineno, fields in enumerate(csv.reader(f), start=1):
            cells = [c.strip() for c in fields]
            while cells and cells[-1] == "":
                cells.pop()
            if not cells:
                continue
            maybe_region = _region_of(",".join(cells))
            if maybe_region:
                region = maybe_region
                continue
            if cells[0].lower() == "day":
                continue

            report.rows_read += 1
            where = f"ligne {lineno} ({region}, {'/'.join(cells[:3])})"
            if len(cells) != len(_COLUMNS):
                fixed = _repair_missing_comma(cells)
                if fixed is None:
                    report.dropped.append(f"{where} : {len(cells)} champs au lieu de {len(_COLUMNS)}")
                    continue
                report.repaired.append(f"{where} : virgule manquante rétablie")
                cells = fixed

            try:
                values = {col: float(v) for col, v in zip(_COLUMNS[:-1], cells[:-1])}
            except ValueError as exc:
                report.dropped.append(f"{where} : valeur non numérique ({exc})")
                continue
            label = " ".join(cells[-1].lower().split())
            if label not in {"fire", "not fire"}:
                report.dropped.append(f"{where} : classe inconnue « {cells[-1]} »")
                continue

            values["region"] = region
            values["fire"] = int(label == "fire")
            records.append(values)

    df = pd.DataFrame.from_records(records)
    df["date"] = pd.to_datetime(
        dict(year=df["year"].astype(int), month=df["month"].astype(int), day=df["day"].astype(int))
    )
    df = df[["date", "region", *ALL_FEATURES, "fire"]].sort_values(["region", "date"]).reset_index(drop=True)
    report.rows_kept = len(df)
    return df, report


def load_dataset(raw_path: Path = RAW_PATH) -> pd.DataFrame:
    """Version courte pour l'application : le tableau propre, sans le rapport."""
    df, _ = load_raw(raw_path)
    return df


def save_clean(df: pd.DataFrame, path: Path = CLEAN_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)
    return path
