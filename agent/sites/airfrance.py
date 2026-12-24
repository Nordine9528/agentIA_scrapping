import re
from pathlib import Path
from urllib.parse import urljoin
from bs4 import BeautifulSoup

from playwright.sync_api import TimeoutError as DelaiDepasse
from agent.chemins import DEBUG

BASE = "https://recrutement.airfrance.com"
SELECTEUR = "h3.ts-offer-list-item__title a"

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
            "infos": infos,
            "url": url,
        })
    return offres


def extraire_description(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    blocs = soup.select(".ts-block-1, .ts-block-2, .ts-block-3")
    return "\n\n".join(b.get_text("\n", strip=True) for b in blocs)