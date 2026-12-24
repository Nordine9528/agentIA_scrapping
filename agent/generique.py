import re
from collections import defaultdict
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import html as html_lib
import json

INDICE_URL = re.compile(r"job|offre|emploi|career|position|vacan|poste|requisition", re.I)
BOUTON = re.compile(r"^(apply|postuler|view|voir|en savoir|learn more|read more|save|details)", re.I)

def signature(lien) -> tuple:
    chaine = [lien, *list(lien.parents)[:3]]
    return tuple((b.name, (b.get("class") or [""])[0]) for b in chaine)

def noter_groupe(liens: list) -> float:
    textes = {l.get_text(" ", strip=True) for l in liens}
    urls = {l["href"] for l in liens}
    if min(len(textes), len(urls)) < 3:
        return 0
    longueur = min(sum(len(t) for t in textes) / len(textes), 60)
    bonus = 3 if sum(bool(INDICE_URL.search(u)) for u in urls) > len(urls) / 2 else 1
    return min(len(textes), len(urls)) * longueur * bonus

def trouver_carte(lien, liens: list):
    ids = {id(l) for l in liens}
    carte = lien
    while carte.parent and sum(id(a) in ids for a in carte.parent.find_all("a")) == 1:
        carte = carte.parent
    return carte

def detecter_offres(html: str, url_page: str, entreprise: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    for zone in soup.select("nav, header, footer, script, style"):
        zone.decompose()
    groupes = defaultdict(list)
    for lien in soup.find_all("a", href=True):
        texte = lien.get_text(" ", strip=True)
        if not texte or BOUTON.match(texte):
            continue
        if not lien["href"].startswith(("#", "javascript:", "mailto:")):
            groupes[signature(lien)].append(lien)
    meilleur = max(groupes.values(), key=noter_groupe, default=[])
    if noter_groupe(meilleur) == 0:
        return []
    offres = {}
    for lien in meilleur:
        titre = lien.find(["h2", "h3", "h4"]) or lien
        url = urljoin(url_page, lien["href"])
        offres[url] = {
            "id": url,
            "entreprise": entreprise,
            "titre": " ".join(titre.get_text(" ").split()),
            "infos": trouver_carte(lien, meilleur).get_text(" | ", strip=True),
            "url": url,
        }
    return list(offres.values())


SUIVANT = ", ".join([
    "a[rel='next']",
    "a[aria-label*='next' i]", "button[aria-label*='next' i]",
    "a[aria-label*='suivant' i]", "button[aria-label*='suivant' i]",
    "a:text-matches('^(next|suivant|load more|show more|voir plus)', 'i')",
    "button:text-matches('^(next|suivant|load more|show more|voir plus)', 'i')",
])


def lister_offres(page, site: dict) -> list[dict]:
    offres = {}
    page.goto(site["url"], wait_until="domcontentloaded")
    for numero in range(site.get("pages_max", 5)):
        page.wait_for_timeout(5000)
        avant = len(offres)
        for offre in detecter_offres(page.content(), page.url, site["nom"]):
            offres[offre["url"]] = offre
        print(site["nom"], "| page", numero + 1, "|", len(offres), "offres")
        bouton = page.locator(site.get("suivant", SUIVANT))
        if len(offres) == avant or bouton.count() == 0:
            break
        bouton.first.evaluate("el => el.click()")
    return list(offres.values())


def extraire_description(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            donnees = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        for bloc in donnees if isinstance(donnees, list) else [donnees]:
            if isinstance(bloc, dict) and bloc.get("@type") == "JobPosting":
                texte = html_lib.unescape(bloc.get("description") or "")
                return BeautifulSoup(texte, "html.parser").get_text("\n", strip=True)
    for zone in soup.select("nav, header, footer, script, style, form"):
        zone.decompose()
    return (soup.find("main") or soup.body or soup).get_text("\n", strip=True)


def lire_description(page, offre: dict) -> str:
    page.goto(offre["url"], wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    return extraire_description(page.content())