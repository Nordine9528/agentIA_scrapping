from agent.collecte import collecter
import json
from collections import Counter

if __name__ == "__main__":
    offres = collecter(limite=20)

    compteur = Counter(offre["entreprise"] for offre in offres)

    for entreprise, nb in compteur.most_common():
        print(f"{entreprise}: {nb}")

    print(f"Total: {len(offres)}")