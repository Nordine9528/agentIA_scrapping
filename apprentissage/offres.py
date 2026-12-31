"""Chargement et nettoyage des offres + variables calculées à la main."""
import json
import re
from collections import defaultdict
from pathlib import Path
import yaml

# Ton intérêt /5 par entreprise (repris de ton tableau de suivi). À modifier librement.
SITES = Path(__file__).resolve().parent.parent / "config" / "sites.yaml"
INTERET = {site["nom"]: site["interet"]
           for site in yaml.safe_load(SITES.read_text(encoding="utf-8"))
           if "nom" in site and "interet" in site}
INTERET_DEFAUT = 2.5


def charger(*chemins):
    """Lit un ou plusieurs JSON, dédoublonne par id et vide les descriptions ratées."""
    offres = {}
    for chemin in chemins:
        with open(chemin, encoding="utf-8") as f:
            for o in json.load(f):
                offres[o["id"]] = o
    offres = list(offres.values())

    # Une même description sur plusieurs offres = le scraper a lu la page liste.
    titres = defaultdict(set)
    for o in offres:
        titres[o.get("description") or ""].add(o["titre"])
    ratees = 0
    for o in offres:
        d = o.get("description") or ""
        if d and (len(titres[d]) > 1 or re.match(r"We have \d+ open positions", d)):
            o["description"] = ""
            ratees += 1
    if ratees:
        print(f"[attention] {ratees} description(s) inutilisable(s) ignorée(s) (page liste scrapée)")
    return offres


def interet(entreprise):
    return INTERET.get(entreprise, INTERET_DEFAUT)


def annees_experience(texte):
    """Plus grand nombre d'années demandé à proximité du mot 'expérience'."""
    trouve = [0]
    for m in re.finditer(r"(\d+)\s*\+?\s*(?:ans|years?)\b", texte, re.I):
        autour = texte[max(0, m.start() - 75): m.end() + 75]
        if re.search(r"exp[ée]rience", autour, re.I) and int(m[1]) <= 15:
            trouve.append(int(m[1]))
    return max(trouve)


def variables(o):
    """Variables numériques, à peu près entre 0 et 1."""
    titre = o["titre"].lower()
    tout = f"{o['titre']}\n{o.get('infos', '')}\n{o.get('description', '')}"
    entete = f"{titre} {o.get('infos', '').lower()}"
    return {
        "interet_entreprise": interet(o["entreprise"]) / 5,
        "annees_experience": annees_experience(tout) / 10,
        "stage": float(bool(re.search(r"\b(stage|intern|internship|placement)\b", entete))),
        "graduate": float(bool(re.search(r"graduate|jeune dipl|junior", entete))),
        "senior": float(bool(re.search(r"\b(senior|principal|lead|manager|director|responsable|chef)\b", titre))),
        "sans_description": float(not o.get("description")),
    }
