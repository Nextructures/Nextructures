import sys as _sys
from pathlib import Path as _PathsPath
_openbim_root = _PathsPath(__file__).resolve().parent
while _openbim_root != _openbim_root.parent and not (_openbim_root / 'core' / 'paths.py').exists():
    _openbim_root = _openbim_root.parent
if str(_openbim_root) not in _sys.path:
    _sys.path.insert(0, str(_openbim_root))
from core.paths import ws_path
import math
import sys
sys.path.insert(0, str(ws_path(r"OpenBIM")))

from core.volumetric_bolt_engine import BoltStandardSpecs

# Define multi-standard specifications
specs_table = {
    # DIN 6914 (HV)
    (12.0, "6914"): BoltStandardSpecs(12.0, "DIN 6914", 22.0, 23.91, 8.0, 10.0, 24.0, 3.0, 13.0, 1.75, 84.3, 1000.0),
    (16.0, "6914"): BoltStandardSpecs(16.0, "DIN 6914", 27.0, 29.56, 10.0, 13.0, 30.0, 4.0, 18.0, 2.0, 157.0, 1000.0),
    (20.0, "6914"): BoltStandardSpecs(20.0, "DIN 6914", 32.0, 35.03, 13.0, 16.0, 37.0, 4.0, 22.0, 2.5, 245.0, 1000.0),
    (22.0, "6914"): BoltStandardSpecs(22.0, "DIN 6914", 36.0, 39.55, 14.0, 18.0, 39.0, 4.0, 24.0, 2.5, 303.0, 1000.0),
    (24.0, "6914"): BoltStandardSpecs(24.0, "DIN 6914", 41.0, 45.20, 15.0, 19.0, 44.0, 4.0, 26.0, 3.0, 353.0, 1000.0),
    (27.0, "6914"): BoltStandardSpecs(27.0, "DIN 6914", 46.0, 50.85, 17.0, 22.0, 50.0, 5.0, 30.0, 3.0, 459.0, 1000.0),
    (30.0, "6914"): BoltStandardSpecs(30.0, "DIN 6914", 50.0, 55.37, 19.0, 24.0, 56.0, 5.0, 33.0, 3.5, 561.0, 1000.0),
    (36.0, "6914"): BoltStandardSpecs(36.0, "DIN 6914", 60.0, 66.44, 23.0, 29.0, 66.0, 6.0, 39.0, 4.0, 817.0, 1000.0),

    # DIN 7990 (Grade 4.6 / 8.8)
    (12.0, "7990"): BoltStandardSpecs(12.0, "DIN 7990", 18.0, 19.85, 8.0, 10.0, 24.0, 3.0, 13.0, 1.75, 84.3, 400.0),
    (16.0, "7990"): BoltStandardSpecs(16.0, "DIN 7990", 24.0, 26.17, 10.0, 13.0, 30.0, 3.0, 18.0, 2.0, 157.0, 400.0),
    (20.0, "7990"): BoltStandardSpecs(20.0, "DIN 7990", 30.0, 32.95, 13.0, 16.0, 37.0, 3.0, 22.0, 2.5, 245.0, 400.0),
    (24.0, "7990"): BoltStandardSpecs(24.0, "DIN 7990", 36.0, 39.55, 15.0, 19.0, 44.0, 4.0, 26.0, 3.0, 353.0, 400.0),
    (30.0, "7990"): BoltStandardSpecs(30.0, "DIN 7990", 46.0, 50.85, 19.0, 24.0, 56.0, 4.0, 33.0, 3.5, 561.0, 400.0),

    # ASTM A325 / F3125 (Heavy Hex Structural Bolts)
    (12.7, "A325"): BoltStandardSpecs(12.7, "ASTM A325", 22.2, 25.4, 7.9, 12.3, 26.9, 3.0, 14.3, 1.95, 91.5, 830.0),
    (15.875, "A325"): BoltStandardSpecs(15.875, "ASTM A325", 27.0, 30.8, 9.9, 15.5, 33.3, 3.8, 17.5, 2.31, 146.0, 830.0),
    (19.05, "A325"): BoltStandardSpecs(19.05, "ASTM A325", 31.75, 36.66, 11.9, 18.7, 37.3, 3.8, 20.64, 2.54, 215.0, 830.0),
    (22.225, "A325"): BoltStandardSpecs(22.225, "ASTM A325", 36.5, 42.15, 13.9, 21.8, 44.4, 4.6, 23.81, 2.82, 298.0, 830.0),
    (25.4, "A325"): BoltStandardSpecs(25.4, "ASTM A325", 41.28, 47.66, 15.5, 24.6, 50.8, 4.6, 26.99, 3.18, 391.0, 830.0),
    (28.575, "A325"): BoltStandardSpecs(28.575, "ASTM A325", 46.0, 53.18, 17.5, 27.8, 57.1, 4.6, 30.16, 3.63, 492.0, 725.0),
    (31.75, "A325"): BoltStandardSpecs(31.75, "ASTM A325", 50.8, 58.7, 19.8, 30.9, 63.5, 4.6, 33.34, 3.63, 621.0, 725.0),
    (38.1, "A325"): BoltStandardSpecs(38.1, "ASTM A325", 60.3, 69.7, 24.2, 37.3, 76.2, 4.6, 39.69, 4.23, 908.0, 725.0),

    # ASTM F1554 Anchor Rods
    (19.05, "F1554"): BoltStandardSpecs(19.05, "ASTM F1554", 31.75, 36.66, 11.9, 18.7, 45.0, 6.0, 22.0, 2.54, 215.0, 400.0),
    (25.4, "F1554"): BoltStandardSpecs(25.4, "ASTM F1554", 41.28, 47.66, 15.5, 24.6, 60.0, 8.0, 28.0, 3.18, 391.0, 400.0),
    (31.75, "F1554"): BoltStandardSpecs(31.75, "ASTM F1554", 50.8, 58.7, 19.8, 30.9, 75.0, 10.0, 35.0, 3.63, 621.0, 400.0),
    (38.1, "F1554"): BoltStandardSpecs(38.1, "ASTM F1554", 60.3, 69.7, 24.2, 37.3, 90.0, 12.0, 42.0, 4.23, 908.0, 400.0),
}

print("Validated multi-standard specs count:", len(specs_table))
