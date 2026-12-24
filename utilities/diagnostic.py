from bs4 import BeautifulSoup
from agent.chemins import DEBUG
from agent.generique import INDICE_URL

FICHIERS = ["Mercedes_F1_Team", "Johnson_Johnson", "Emirates", "Airbus",
            "Cadillac_F1", "Akamai", "TSMC", "Dassault_Systèmes"]

for nom in FICHIERS:
    print("\n=====", nom)
    chemin = DEBUG / f"{nom}.html"
    if not chemin.exists():
        print("fichier absent")
        continue
    html = chemin.read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    liens = soup.find_all("a", href=True)
    print("titre :", soup.title.get_text(strip=True)[:80] if soup.title else None)
    print("taille :", len(html), "| liens :", len(liens))
    for cadre in soup.find_all("iframe"):
        print("iframe :", (cadre.get("src") or "")[:120])
    suspects = [l for l in liens if INDICE_URL.search(l["href"])]
    print("liens qui ressemblent à des offres :", len(suspects))
    for l in suspects[-6:]:
        parents = " < ".join(b.name for b in list(l.parents)[:5])
        print("  -", repr(l.get_text(" ", strip=True)[:50]), "| aria :", (l.get("aria-label") or "")[:50])
        print("     ", l["href"][:100], "|", parents)
    for balise in soup(["script", "style", "noscript"]):
        balise.decompose()
    print("texte :", soup.get_text(" ", strip=True)[:300])