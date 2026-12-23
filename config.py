"""Chemins, zones et constantes figées par initial_plan.md."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RAW, DB, OUT, VIZ = ROOT / "data" / "raw", ROOT / "db", ROOT / "output", ROOT / "visualization"
for _p in (RAW, DB, OUT, VIZ):
    _p.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "research-script/1.0", "Accept-Encoding": "gzip"}
GPSJAM = "https://gpsjam.org/data/"
PORTWATCH = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/"
             "FeatureServer/0/query")
START, END = "2022-02-14", "2026-12-22"
PAUSE = 1.0                      # s entre deux requêtes gpsjam

# Polygones (lat, lon), appliqués au centre des hexagones
ZONES = {
    "gulf": [(30.6, 47.5), (30.6, 50.3), (28.6, 52.3), (27.6, 55.0), (27.6, 57.3), (25.8, 60.0), (22.8, 60.0), (23.6, 57.5),
             (23.6, 51.0), (25.5, 49.3), (28.3, 47.3)],
    "hormuz": [(27.6, 54.5), (27.6, 57.5), (24.5, 57.5), (24.5, 54.5)],
    "redsea": [(28.2, 32.2), (28.2, 35.5), (21.0, 40.0), (12.3, 44.2), (12.3, 42.0), (18.0, 37.0), (24.0, 34.8)],
    "eastmed": [(37.0, 28.0), (37.0, 36.6), (31.0, 36.0), (31.0, 28.0)],
    "baltic": [(60.5, 17.0), (60.5, 29.0), (53.5, 29.0), (53.5, 17.0)],
    "blacksea": [(47.0, 27.5), (47.0, 41.5), (41.0, 41.5), (41.0, 27.5)],
    "texas": [(34.0, -104.0), (34.0, -96.0), (28.0, -96.0), (28.0, -104.0)],
}
CONTROLS = ("redsea", "eastmed", "baltic", "blacksea", "texas")
MAPBOX = (20.0, 42.0, 33.5, 64.0)   # sud, ouest, nord, est : hexagones gardés pour la carte
EPS = 0.005
MIN_AC, MIN_COVER, MIN_TRAFFIC = 3, 0.50, 0.30
MED_WIN, LONG_WIN, SMOOTH, CARRY = 60, 365, 3, 5
HORIZONS = (1, 5, 22)
MIN_TRAIN = 250
SEED = 20261223
