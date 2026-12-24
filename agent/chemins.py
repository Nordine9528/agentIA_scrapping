from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "config"
DATA = RACINE / "data"
DEBUG = DATA / "debug"
DEBUG.mkdir(parents=True, exist_ok=True)