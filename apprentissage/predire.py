"""Classe de nouvelles offres :  python predire.py nouvelles_offres.json"""
import sys

import joblib

from offres import charger


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    offres = charger(*sys.argv[1:])
    p = joblib.load("data/apprentissage/modele.joblib").predict_proba(offres)[:, 1]
    for score, o in sorted(zip(p, offres), key=lambda x: -x[0]):
        print(f"{score:.2f}  {o['entreprise']:<18} {o['titre']}\n      {o['url']}")


if __name__ == "__main__":
    main()
