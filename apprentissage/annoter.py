"""Annotation au clavier :  python annoter.py offres.json [autres.json]
Chaque réponse est enregistrée tout de suite ; relance le script pour reprendre."""
import json
import os
import random
import sys
import textwrap

from offres import charger

FICHIER = "data/apprentissage/annotations.json"


def lire_annotations():
    if not os.path.exists(FICHIER):
        return {}
    with open(FICHIER, encoding="utf-8") as f:
        return json.load(f)


def enregistrer(annotations):
    os.makedirs("data/apprentissage", exist_ok=True)
    with open(FICHIER + ".tmp", "w", encoding="utf-8") as f:
        json.dump(annotations, f, ensure_ascii=False, indent=2)
    os.replace(FICHIER + ".tmp", FICHIER)


def ordonner(offres):
    """Au hasard au début ; ensuite, les offres où le modèle hésite le plus d'abord."""
    random.shuffle(offres)
    if offres and os.path.exists("data/apprentissage/modele.joblib"):
        import joblib
        p = joblib.load("data/apprentissage/modele.joblib").predict_proba(offres)[:, 1]
        offres = [o for _, o in sorted(zip(abs(p - 0.5), offres), key=lambda x: x[0])]
    return offres


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    annotations = lire_annotations()
    reste = ordonner([o for o in charger(*sys.argv[1:]) if o["id"] not in annotations])
    print(f"{len(annotations)} annotée(s), {len(reste)} à faire")

    for i, o in enumerate(reste, 1):
        print("\n" + "=" * 80)
        print(f"[{i}/{len(reste)}] {o['entreprise']} : {o['titre']}")
        print(o.get("infos", ""), "\n" + o["url"], "\n")
        print(textwrap.shorten(o.get("description") or "(pas de description)", 1200, placeholder=" [...]"))
        rep = ""
        while rep not in ("o", "n", "p", "q"):
            rep = input("\nTu postulerais ? [o]ui / [n]on / [p]asser / [q]uitter : ").strip().lower()
        if rep == "q":
            break
        if rep != "p":
            # On garde l'offre entière : elle aura disparu du site dans quelques semaines.
            annotations[o["id"]] = {"choix": int(rep == "o"), "offre": o}
            enregistrer(annotations)

    oui = sum(a["choix"] for a in annotations.values())
    print(f"\nTotal : {len(annotations)} annotée(s), dont {oui} oui")


if __name__ == "__main__":
    main()
