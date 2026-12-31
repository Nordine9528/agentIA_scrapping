"""Compare les modèles puis enregistre le meilleur :
    python entrainer.py                  (TF-IDF, rien à télécharger)
    python entrainer.py --encodeur e5    (embeddings, demande sentence-transformers)"""
import argparse
import json
import sys

import joblib
import numpy as np
from sklearn.metrics import average_precision_score
from sklearn.model_selection import RepeatedStratifiedKFold

from modele import construire
from offres import interet


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--encodeur", choices=["tfidf", "e5"], default="tfidf")
    args = ap.parse_args()

    with open("data/apprentissage/annotations.json", encoding="utf-8") as f:
        annotations = list(json.load(f).values())
    X = np.array([a["offre"] for a in annotations], dtype=object)
    y = np.array([a["choix"] for a in annotations])
    minorite = min(y.sum(), len(y) - y.sum())
    print(f"{len(y)} offres annotées, {y.sum()} oui")
    if minorite < 3:
        sys.exit("Il faut au moins 3 oui et 3 non pour entraîner. Continue d'annoter.")
    if len(y) < 100 or minorite < 20:
        print("[attention] peu de données : ces scores sont très instables")

    cv = RepeatedStratifiedKFold(n_splits=min(5, minorite), n_repeats=3, random_state=0)
    scores = {"logreg": [], "torch": [], "note entreprise seule": []}
    for train, test in cv.split(np.zeros(len(y)), y):
        for nom in ("logreg", "torch"):
            m = construire(args.encodeur, nom).fit(X[train], y[train])
            scores[nom].append(average_precision_score(y[test], m.predict_proba(X[test])[:, 1]))
        notes = [interet(o["entreprise"]) for o in X[test]]
        scores["note entreprise seule"].append(average_precision_score(y[test], notes))

    print("\nPrécision moyenne en validation croisée (1 = classement parfait)")
    print(f"  {'hasard':<24}{y.mean():.2f}")
    for nom, s in scores.items():
        print(f"  {nom:<24}{np.mean(s):.2f} ± {np.std(s):.2f}")

    # PyTorch n'est retenu que s'il bat réellement la version simple.
    meilleur = "torch" if np.mean(scores["torch"]) > np.mean(scores["logreg"]) + 0.02 else "logreg"
    joblib.dump(construire(args.encodeur, meilleur).fit(X, y), "data/apprentissage/modele.joblib")
    print(f"\nModèle retenu : {meilleur} -> data/apprentissage/modele.joblib")


if __name__ == "__main__":
    main()
