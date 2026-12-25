import re
import unicodedata
import yaml
from agent.chemins import CONFIG

def charger_profil() -> dict:
    return yaml.safe_load((CONFIG / "profil.yaml").read_text(encoding="utf-8"))

def normaliser(texte: str) -> str:
    decompose = unicodedata.normalize("NFKD", texte)
    return "".join(c for c in decompose if not unicodedata.combining(c)).lower()

def contient(texte: str, mot: str) -> bool:
    motif = r"(?<!\w)" + re.escape(normaliser(mot)) + r"[sx]?(?!\w)"
    return re.search(motif, normaliser(texte)) is not None

def titre_interessant(titre: str, profil: dict) -> bool:
    if any(contient(titre, mot) for mot in profil["exclus"]):
        return False
    return any(contient(titre, mot) for mot in profil["postes"])