from pathlib import Path
from playwright.sync_api import sync_playwright


def charger_html(url: str) -> str:
    with sync_playwright() as p:
        navigateur = p.chromium.launch(headless=True)
        page = navigateur.new_page()
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        html = page.content()
        navigateur.close()
        return html



if __name__ == "__main__":
    base = "https://recrutement.airfrance.com/offre-de-emploi/"
    pages = {
        "page.html": base + "liste-toutes-offres.aspx?all=1&mode=list",
        "offre.html": base + "emploi-ingenieur-e-devops-middleware-f-h_25902.aspx",
    }
    for fichier, url in pages.items():
        html = charger_html(url)
        Path(fichier).write_text(html, encoding="utf-8")
        print(fichier, len(html), "caractères")