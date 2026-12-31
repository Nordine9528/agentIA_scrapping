import re
from pathlib import Path
import yaml
from offres import annees_experience

PROFIL = Path(__file__).resolve().parent.parent / "config" / "profil.yaml"
COMPETENCES = yaml.safe_load(PROFIL.read_text(encoding="utf-8"))["competences"]
FICHIER_SITES = PROFIL.parent / "sites.yaml"
SITES = {site.get("nom"): site for site in yaml.safe_load(FICHIER_SITES.read_text(encoding="utf-8"))}

CONTRATS = {
    "Stage": r"\bstage\b|\bstagiaire\b|\bintern(ship)?\b",
    "Alternance": r"\balternan(ce|t|te)\b|\bapprenti(e|ssage|ceship)?\b",
    "CDD": r"\bCDD\b|fixed[- ]term",
    "CDI": r"\bCDI\b|\bpermanent\b",
}
MISSIONS = [
    r"mission|activités principales|responsibilities|what you.ll do|what you will do|what to expect|your impact",
    r"description du poste|the role|^role|overview|meet the team",
]
PROFIL_DEMANDE = [
    r"profil|minimum qualifications|requirements|who you are|what we.re looking for|about you",
    r"qualifications|compétences|skills",
]

def contrat(offre):
    description = offre.get("description") or ""
    for nom, motif in CONTRATS.items():
        if re.search(motif, offre["titre"], re.I):
            return nom
    for nom in ("CDD", "CDI"):
        if re.search(CONTRATS[nom], description, re.I):
            return nom
    return "non précisé"

def lieu(offre):
    description = offre.get("description") or ""
    trouve = re.search(r"Localisation du poste[^\n]*\n(?:Localisation du poste\n)?([^\n]+)", description)
    if trouve:
        return trouve[1]
    morceaux = [m.strip() for m in offre.get("infos", "").split(" | ")]
    for i, morceau in enumerate(morceaux[:-1]):
        if re.fullmatch(r"(localisation|locations?) ?:?", morceau, re.I):
            departement = morceaux[i + 2] if re.fullmatch(r"\(\w+\)", "".join(morceaux[i + 2:i + 3])) else ""
            return f"{morceaux[i + 1]} {departement}".strip()
        if re.match(r"CDI|CDD|convention de stage|alternance|contrat", morceau, re.I):
            return morceaux[i + 1]
    for morceau in morceaux:
        plusieurs = re.match(r"available in (\d+) locations", morceau, re.I)
        if plusieurs:
            return f"{plusieurs[1]} lieux possibles, voir l'offre"
        if morceau != offre["titre"] and len(morceau) < 60 and re.search(r" · |\w, [A-Z]", morceau):
            return morceau
    site = SITES.get(offre["entreprise"], {})
    return f"non précisé (site : {site.get('ville', '?')}, {site.get('pays', '?')})"

def extrait(description, motifs, taille=450):
    lignes = [ligne.strip() for ligne in description.split("\n") if ligne.strip()]
    for motif in motifs:
        for i, ligne in enumerate(lignes):
            est_un_titre = len(ligne) < 80 and ligne[0].isupper() and ligne[-1] not in ".,;"
            suite = " ".join(lignes[i + 1:])
            if est_un_titre and re.search(motif, ligne, re.I) and len(suite) > 100:
                return suite[:taille].rsplit(" ", 1)[0] + " […]"
    return ""

def fiche(offre):
    description = offre.get("description") or ""
    trouvees = [mot for mot in COMPETENCES
                if re.search(r"(?<!\w)" + re.escape(mot) + r"(?!\w)", description, re.I)]
    return {
        "lieu": lieu(offre),
        "contrat": contrat(offre),
        "experience": annees_experience(description),
        "competences": trouvees,
        "missions": extrait(description, MISSIONS) or description[:450],
        "profil": extrait(description, PROFIL_DEMANDE),
    }