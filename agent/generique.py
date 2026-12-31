import re
from collections import defaultdict
from urllib.parse import urljoin, urlsplit, urlunsplit, parse_qsl, urlencode
from bs4 import BeautifulSoup
import html as html_lib
import json

INDICE_URL = re.compile(r"job|offre|emploi|career|position|vacan|poste|requisition", re.I)

SUIVANT = ", ".join([
    "a[rel='next']",
    "a[aria-label*='next' i]", "button[aria-label*='next' i]",
    "a[aria-label*='suivant' i]", "button[aria-label*='suivant' i]",
    "a:text-matches('^(next|suivant|load more|show more|voir plus)', 'i')",
    "button:text-matches('^(next|suivant|load more|show more|voir plus)', 'i')",
])

POSTULER = re.compile(r"^(apply|postuler|save|login)", re.I)
DETAILS = re.compile(r"^(view|see|voir|en savoir|learn more|read more|more|details|détails)", re.I)
BLOCAGE = re.compile(r"just a moment|access denied|captcha|are you a robot|security check", re.I)

def signature(lien) -> tuple:
    chaine = [lien, *list(lien.parents)[:3]]
    return tuple((b.name, (b.get("class") or [""])[0]) for b in chaine)

def trouver_carte(lien, liens: list):
    urls = {l["href"] for l in liens}
    carte = lien
    while carte.parent and len({a.get("href") for a in carte.parent.find_all("a")} & urls) == 1:
        carte = carte.parent
    return carte

def trouver_titre(lien, liens: list) -> str:
    texte = lien.get_text(" ", strip=True)
    if texte and not DETAILS.match(texte):
        entete = lien.find(["h2", "h3", "h4"])
        source = entete.get_text(" ") if entete else next(lien.stripped_strings)
        return " ".join(source.split())
    carte = trouver_carte(lien, liens)
    entete = carte.find(["h2", "h3", "h4", "h5"])
    if entete and entete.get_text(strip=True):
        return " ".join(entete.get_text(" ").split())
    for morceau in carte.stripped_strings:
        if not DETAILS.match(morceau) and not POSTULER.match(morceau):
            return " ".join(morceau.split())
    return ""

def noter_groupe(liens: list) -> float:
    titres = {trouver_titre(l, liens) for l in liens} - {""}
    urls = {l["href"] for l in liens}
    nombre = min(len(titres), len(urls))
    if nombre < 3:
        return 0
    longueur = min(sum(len(t) for t in titres) / len(titres), 60)
    bonus = 3 if sum(bool(INDICE_URL.search(u)) for u in urls) > len(urls) / 2 else 1
    return nombre * longueur * bonus

def detecter_offres(html: str, url_page: str, entreprise: str, selecteur: str = None) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    for zone in soup.select("nav, header, footer, script, style"):
        zone.decompose()
    if selecteur:
        meilleur = soup.select(selecteur)
    else:
        groupes = defaultdict(list)
        for lien in soup.find_all("a", href=True):
            if POSTULER.match(lien.get_text(" ", strip=True)):
                continue
            if not lien["href"].startswith(("#", "javascript:", "mailto:")):
                groupes[signature(lien)].append(lien)
        meilleur = max(groupes.values(), key=noter_groupe, default=[])
        if noter_groupe(meilleur) == 0:
            return []
    offres = {}
    for lien in meilleur:
        titre = trouver_titre(lien, meilleur)
        url = nettoyer_url(urljoin(url_page, lien["href"]))
        if not titre or url in offres or "changefacet" in url:
            continue
        offres[url] = {
            "id": url,
            "entreprise": entreprise,
            "titre": titre,
            "infos": trouver_carte(lien, meilleur).get_text(" | ", strip=True),
            "url": url,
        }
    return list(offres.values())

def ouvrir(page, site: dict) -> None:
    page.goto(site["url"], wait_until="domcontentloaded")
    if "attendre" in site:
        page.wait_for_selector(site["attendre"], timeout=30000)
    page.wait_for_timeout(5000)
    if BLOCAGE.search(page.title()):
        raise RuntimeError("le site refuse les robots : " + page.title())

def lister_offres(page, site: dict, garder, limite=None) -> list[dict]:
    ouvrir(page, site)
    vues, gardees = {}, {}
    trouvees = detecter_offres(page.content(), page.url, site["nom"], site.get("liens"))
    for numero in range(site.get("pages_max", 50)):
        for offre in trouvees:
            vues[offre["url"]] = offre
            if garder(offre["titre"]):
                gardees[offre["url"]] = offre
        print(site["nom"], "| page", numero + 1, "|", len(gardees), "gardées sur", len(vues), "vues")
        bouton = page.locator(site.get("suivant", SUIVANT))
        if (limite and len(gardees) >= limite) or bouton.count() == 0:
            break
        bouton.first.evaluate("el => el.click()")
        trouvees = attendre_nouvelles(page, site, vues)
        if not trouvees:
            break
    return list(gardees.values())[:limite]


def extraire_description(html: str, selecteur: str = None) -> str:
    soup = BeautifulSoup(html, "html.parser")
    if selecteur:
        return "\n\n".join(b.get_text("\n", strip=True) for b in soup.select(selecteur))
    for script in soup.find_all("script", type="application/ld+json"):
        try:
            donnees = json.loads(script.string or "")
        except json.JSONDecodeError:
            continue
        for bloc in donnees if isinstance(donnees, list) else [donnees]:
            if isinstance(bloc, dict) and bloc.get("@type") == "JobPosting":
                texte = html_lib.unescape(bloc.get("description") or "")
                return BeautifulSoup(texte, "html.parser").get_text("\n", strip=True)
    for zone in soup.select("nav, header, footer, script, style"):
        zone.decompose()
    return (soup.find("main") or soup.body or soup).get_text("\n", strip=True)


def lire_description(page, offre: dict, site: dict) -> str:
    page.goto(offre["url"], wait_until="domcontentloaded")
    page.wait_for_timeout(3000)
    texte = extraire_description(page.content(), site.get("description"))
    if len(texte) < 500 and BLOCAGE.search(texte):
        raise RuntimeError("le site bloque la lecture des offres")
    return texte

def nettoyer_url(url: str) -> str:
    parties = urlsplit(url)
    params = [(c, v) for c, v in parse_qsl(parties.query, keep_blank_values=True) if c != "page"]
    return str(urlunsplit(parties._replace(query=urlencode(params))))


def attendre_nouvelles(page, site: dict, offres: dict) -> list[dict]:
    for essai in range(5):
        page.wait_for_timeout(3000)
        trouvees = detecter_offres(page.content(), page.url, site["nom"], site.get("liens"))
        if any(o["url"] not in offres for o in trouvees):
            return trouvees
    return []