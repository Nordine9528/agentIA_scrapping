import json
import yaml
from playwright.sync_api import sync_playwright
from agent.chemins import CONFIG, DATA
from agent.generique import lister_offres, lire_description

def collecter(limite=None) -> list[dict]:
    sites = yaml.safe_load((CONFIG / "sites.yaml").read_text(encoding="utf-8"))
    toutes = []
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=False)
        page = navigateur.new_page()
        for site in sites:
            if not site.get("actif", True):
                continue
            try:
                offres = lister_offres(page, site)[:limite]
                for offre in offres:
                    offre["description"] = lire_description(page, offre)
                    print("  ", len(offre["description"]), "caractères |", offre["titre"])
                toutes.extend(offres)
            except Exception as erreur:
                print("ÉCHEC", site["nom"], ":", erreur)
        navigateur.close()
    (DATA / "offres.json").write_text(
        json.dumps(toutes, ensure_ascii=False, indent=2), encoding="utf-8")
    return toutes