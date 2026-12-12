"""Télécharge le jeu de données « Algerian Forest Fires » depuis le dépôt UCI.

Usage :
    python scripts/download_data.py

Le fichier CSV est enregistré dans data/raw/algerian_forest_fires.csv.
"""
from __future__ import annotations

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

URL = "https://archive.ics.uci.edu/static/public/547/algerian+forest+fires+dataset.zip"
ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "data" / "raw" / "algerian_forest_fires.csv"


def main() -> int:
    if TARGET.exists():
        print(f"Déjà présent : {TARGET.relative_to(ROOT)}")
        return 0

    print(f"Téléchargement depuis {URL} ...")
    with urllib.request.urlopen(URL, timeout=60) as response:
        archive = zipfile.ZipFile(io.BytesIO(response.read()))

    csv_names = [n for n in archive.namelist() if n.lower().endswith(".csv")]
    if not csv_names:
        print("Aucun fichier CSV dans l'archive :", archive.namelist())
        return 1
    # La version corrigée par les auteurs porte « UPDATE » dans son nom.
    csv_names.sort(key=lambda n: "update" not in n.lower())
    chosen = csv_names[0]

    TARGET.parent.mkdir(parents=True, exist_ok=True)
    TARGET.write_bytes(archive.read(chosen))
    print(f"Enregistré : {TARGET.relative_to(ROOT)} (depuis {chosen})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
