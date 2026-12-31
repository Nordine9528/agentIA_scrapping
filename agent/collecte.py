import json
import yaml
from playwright.sync_api import sync_playwright
from agent.chemins import CONFIG, DATA
from agent.generique import lister_offres, lire_description
from agent.matching import charger_profil, titre_interessant

def collecter(limite=None) -> list[dict]:
    profil = charger_profil()
    sites = yaml.safe_load((CONFIG / "sites.yaml").read_text(encoding="utf-8"))
    toutes = []
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=True)
        page = navigateur.new_page()
        for site in sites:

            if not site.get("actif", True):
                continue

            if "nom" not in site or "url" not in site:
                print("IGNORÉ, nom ou url manquant :", site)
                continue
            try:
                offres = lister_offres(page, site, lambda titre: titre_interessant(titre, profil), limite)
                print(site["nom"], ":", len(offres), "offres retenues")
                for offre in offres:
                    offre["description"] = lire_description(page, offre, site)
                    print("  ", len(offre["description"]), "caractères |", offre["titre"])
                toutes.extend(offres)
            except Exception as erreur:
                print("ÉCHEC", site["nom"], ":", erreur)
        navigateur.close()
    (DATA / "offres.json").write_text(
        json.dumps(toutes, ensure_ascii=False, indent=2), encoding="utf-8")
    return toutes