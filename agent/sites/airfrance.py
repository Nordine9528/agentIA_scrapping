import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from playwright.sync_api import TimeoutError as DelaiDepasse
from agent.chemins import DEBUG  # agent.chemin si tu as gardé ce nom

BASE = "https://recrutement.airfrance.com"
URL = BASE + "/offre-de-emploi/liste-toutes-offres.aspx?all=1&mode=list"
SELECTEUR = "h3.ts-offer-list-item__title a"
SUIVANT = "a[id$='_Pagination_linkSuivPage']"

def extraire_offres(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    offres = []
    for lien in soup.select(SELECTEUR):
        carte = lien.find_parent("li")
        infos = [li.get_text(" ", strip=True)
                 for li in carte.select("ul.ts-offer-list-item__description li")]
        url = urljoin(BASE, lien["href"])
        numero = re.search(r"_(\d+)\.aspx", url)
        offres.append({
            "id": numero.group(1) if numero else url,
            "entreprise": "Air France",
            "titre": " ".join(lien.get_text().split()),
            "contrat": infos[0] if len(infos) > 0 else None,
            "lieu": infos[1] if len(infos) > 1 else None,
            "url": url,
        })
    return offres

def extraire_description(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    blocs = soup.select(".ts-block-1, .ts-block-2, .ts-block-3")
    return "\n\n".join(b.get_text("\n", strip=True) for b in blocs)

def lister_offres(page) -> list[dict]:
    offres = {}
    page.goto(URL, wait_until="domcontentloaded")
    while True:
        page.wait_for_timeout(4000)
        avant = len(offres)
        for offre in extraire_offres(page.content()):
            offres[offre["id"]] = offre
        print(len(offres), "offres trouvées")
        bouton = page.locator(SUIVANT)
        if len(offres) == avant or bouton.count() == 0:
            return list(offres.values())
        bouton.first.evaluate("el => el.click()")

def lire_description(page, offre: dict) -> str:
    for essai in range(2):
        page.goto(offre["url"], wait_until="domcontentloaded")
        try:
            page.wait_for_selector(".ts-block-0", state="attached", timeout=10000)
        except DelaiDepasse:
            print("   essai", essai + 1, "raté :", page.url)
            continue
        return extraire_description(page.content())
    (DEBUG / f"echec_{offre['id']}.html").write_text(page.content(), encoding="utf-8")
    return ""