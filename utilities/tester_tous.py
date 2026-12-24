import re
import yaml
from playwright.sync_api import sync_playwright
from agent.chemins import CONFIG, DEBUG
from agent.generique import detecter_offres

sites = yaml.safe_load((CONFIG / "sites.yaml").read_text(encoding="utf-8"))
bilan = []

with sync_playwright() as p:
    navigateur = p.chromium.launch(headless=True)
    for site in sites:
        page = navigateur.new_page()
        try:
            page.goto(site["url"], wait_until="domcontentloaded")
            page.wait_for_timeout(8000)
            html = page.content()
            fichier = re.sub(r"\W+", "_", site["nom"]) + ".html"
            (DEBUG / fichier).write_text(html, encoding="utf-8")
            offres = detecter_offres(html, page.url, site["nom"])
            bilan.append((site["nom"], len(offres), [o["titre"][:60] for o in offres[:3]]))
        except Exception as erreur:
            bilan.append((site["nom"], "ERREUR", [str(erreur).splitlines()[0][:100]]))
        page.close()
    navigateur.close()

print("\n===== BILAN =====")
for nom, nombre, exemples in bilan:
    print(f"{nom:22} {nombre}")
    for exemple in exemples:
        print("     -", exemple)