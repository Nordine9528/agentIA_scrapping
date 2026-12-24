import json
from playwright.sync_api import sync_playwright
from agent.chemins import DATA
from agent.sites import airfrance

SITES = [airfrance]

def collecter(limite=None) -> list[dict]:
    toutes = []
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=False)
        page = navigateur.new_page()
        for site in SITES:
            offres = site.lister_offres(page)[:limite]
            for offre in offres:
                offre["description"] = site.lire_description(page, offre)
                print(len(offre["description"]), "caractères |", offre["titre"])
                page.wait_for_timeout(2000)
            toutes.extend(offres)
        navigateur.close()
    (DATA / "offres.json").write_text(
        json.dumps(toutes, ensure_ascii=False, indent=2), encoding="utf-8")
    return toutes