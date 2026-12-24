from pathlib import Path
from bs4 import BeautifulSoup

soup = BeautifulSoup(Path("echec_24331.html").read_text(encoding="utf-8"), "html.parser")

print("--- blocs ---")
for el in soup.select("[class*='ts-offer-page'], [class*='ts-block']"):
    print(el.name, el.get("class"), len(el.get_text(strip=True)), "caractères")

print("--- titres ---")
for t in soup.find_all(["h1", "h2", "h3"]):
    print(t.name, t.get("class"), t.get_text(" ", strip=True)[:80],
          "| parent :", t.parent.get("id"), t.parent.get("class"))

print("--- texte ---")
for balise in soup(["script", "style"]):
    balise.decompose()
print(soup.get_text("\n", strip=True)[-2500:])