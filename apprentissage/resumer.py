"""Résume les offres en français avec un petit LLM local (Ollama)."""
import json
import os
import time
import ollama
from annoter import lire_annotations
from offres import charger
import shutil
import subprocess

MODELE = "gemma3:4b"
FICHIER = "data/apprentissage/resumes.json"
CONSIGNE = """Tu résumes une offre d'emploi pour un candidat pressé.
Réponds en français, même si l'offre est en anglais, avec exactement ces 4 lignes :
- **Le poste** : ce que fait l'entreprise ou l'équipe et le but du poste, en une phrase.
- **Au quotidien** : les 2 ou 3 tâches principales, avec tes propres mots.
- **Il faut** : diplôme, années d'expérience, outils et langues indispensables.
- **À savoir** : contrat, déplacements, télétravail, horaires ou astreintes.
Utilise seulement ce qui est écrit dans l'offre. Si une information manque, écris « non précisé ».
Pas de phrase d'introduction"""

def lire_resumes():
    if not os.path.exists(FICHIER):
        return {}
    with open(FICHIER, encoding="utf-8") as f:
        return json.load(f)

def enregistrer_resumes(resumes):
    os.makedirs(os.path.dirname(FICHIER), exist_ok=True)
    with open(FICHIER + ".tmp", "w", encoding="utf-8") as f:
        json.dump(resumes, f, ensure_ascii=False, indent=2)
    os.replace(FICHIER + ".tmp", FICHIER)

def demarrer_ollama():
    """Lance le serveur Ollama s'il ne tourne pas déjà."""
    programme = shutil.which("ollama") or os.path.expandvars(r"%LOCALAPPDATA%\Programs\Ollama\ollama.exe")
    for essai in range(15):
        try:
            ollama.list()
            return
        except ConnectionError:
            if essai == 0:
                print("Démarrage d'Ollama...")
                subprocess.Popen([programme, "serve"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(2)
    raise SystemExit("Ollama ne répond pas : lance l'application Ollama puis réessaie.")

def resumer(offre):
    reponse = ollama.chat(
        model=MODELE,
        messages=[
            {"role": "system", "content": CONSIGNE},
            {"role": "user", "content": f"{offre['titre']}\n\n{offre['description'][:12000]}"},
        ],
        options={"temperature": 0, "num_ctx": 8192},
    )
    return reponse["message"]["content"].strip()

def main():
    resumes = lire_resumes()
    annotations = lire_annotations()
    reste = [o for o in charger("data/offres.json")
             if o["id"] not in resumes and o["id"] not in annotations and o.get("description")]
    print(len(reste), "offres à résumer")
    if not reste:
        return
    demarrer_ollama()
    for i, offre in enumerate(reste, 1):
        debut = time.time()
        resumes[offre["id"]] = resumer(offre)
        enregistrer_resumes(resumes)
        print(f"[{i}/{len(reste)}] {time.time() - debut:.0f} s | {offre['titre']}")

if __name__ == "__main__":
    main()