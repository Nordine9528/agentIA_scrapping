import subprocess
import sys
from collections import Counter
from agent.chemins import RACINE
from agent.collecte import collecter

def lancer(*arguments):
    try:
        subprocess.run([sys.executable, *arguments], cwd=RACINE)
    except KeyboardInterrupt:
        print("\nÉtape arrêtée.")

if __name__ == "__main__":
    if "--sans-collecte" not in sys.argv:
        print("=== 1/3 Collecte des offres ===")
        offres = collecter(limite=80)
        for entreprise, nb in Counter(o["entreprise"] for o in offres).most_common():
            print(f"{entreprise}: {nb}")
        print(f"Total: {len(offres)}")

    print("=== 2/3 Résumés (Ctrl+C pour passer à l'interface) ===")
    lancer("apprentissage/resumer.py")

    print("=== 3/3 Interface (Ctrl+C pour quitter) ===")
    lancer("-m", "streamlit", "run", "apprentissage/interface.py", "--server.address", "localhost")