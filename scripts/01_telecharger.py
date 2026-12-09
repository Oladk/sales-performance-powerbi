"""Étape 1 : télécharge les données Contoso V2 (environ 100 000 commandes) et vérifie leur empreinte.

Source : SQLBI, Contoso Data Generator V2, version « Ready to use data » (licence MIT).
https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/tag/ready-to-use-data
"""
import hashlib
from pathlib import Path

import py7zr
import requests

RACINE = Path(__file__).resolve().parents[1]
BRUT = RACINE / "data" / "01_brut"
URL = "https://github.com/sql-bi/Contoso-Data-Generator-V2-Data/releases/download/ready-to-use-data/csv-100k.7z"
SHA256_ATTENDU = "f05a4a9010e6bb0f52845e7850cc114b5cd8df24dec623b475f74c702057944b"  # publié par GitHub pour ce fichier

BRUT.mkdir(parents=True, exist_ok=True)
archive = BRUT / "csv-100k.7z"
if not archive.exists():
    archive.write_bytes(requests.get(URL, timeout=300).content)
sha = hashlib.sha256(archive.read_bytes()).hexdigest()
assert sha == SHA256_ATTENDU, f"Empreinte inattendue : {sha}"
print("Archive vérifiée :", archive.name, round(archive.stat().st_size / 1e6, 1), "Mo")

with py7zr.SevenZipFile(archive) as z:
    z.extractall(BRUT)
for f in sorted(BRUT.rglob("*.csv")):
    print(f.relative_to(BRUT), round(f.stat().st_size / 1e6, 1), "Mo")
