import streamlit as st
from annoter import enregistrer, lire_annotations, ordonner
from offres import charger
from fiche import fiche
from resumer import lire_resumes
"""
streamlit run apprentissage/interface.py --server.address localhost
a lancer dans un terminal
"""
st.set_page_config(page_title="Mes offres", layout="centered")

if "reste" not in st.session_state:
    annotations = lire_annotations()
    offres = charger("data/offres.json")
    st.session_state.annotations = annotations
    st.session_state.reste = ordonner([o for o in offres if o["id"] not in annotations])
    st.session_state.position = 0

annotations = st.session_state.annotations
reste = st.session_state.reste
position = st.session_state.position

def repondre(offre, choix, etranger=False):
    if choix is not None:
        annotations[offre["id"]] = {"choix": choix, "etranger": etranger, "offre": offre}
        enregistrer(annotations)
    st.session_state.position += 1

def revenir():
    st.session_state.position -= 1
    annotations.pop(reste[st.session_state.position]["id"], None)
    enregistrer(annotations)

oui = sum(a["choix"] for a in annotations.values())
etranger = sum(a.get("etranger", False) for a in annotations.values())
st.caption(f"{len(annotations)} réponses : {oui} oui (dont {etranger} à l'étranger), {len(annotations) - oui} non")

if position >= len(reste):
    st.success("Toutes les offres ont été vues.")
    st.button("Revenir", on_click=revenir, disabled=position == 0)
    st.stop()

offre = reste[position]
st.progress(position / len(reste), text=f"Offre {position + 1} sur {len(reste)}")
st.title(offre["titre"])
st.subheader(offre["entreprise"])
st.link_button("Voir l'offre sur le site", offre["url"])

colonnes = st.columns([1, 2, 1, 1.2, 1.2])
colonnes[0].button("Oui", on_click=repondre, args=(offre, 1), shortcut="O", type="primary", width="stretch")
colonnes[1].button("Oui, à l'étranger", on_click=repondre, args=(offre, 1, True), shortcut="E", width="stretch")
colonnes[2].button("Non", on_click=repondre, args=(offre, 0), shortcut="N", width="stretch")
colonnes[3].button("Passer", on_click=repondre, args=(offre, None), shortcut="P", width="stretch")
colonnes[4].button("Revenir", on_click=revenir, disabled=position == 0, width="stretch")

resume = fiche(offre)
annees = resume["experience"]
st.write("**Lieu :**", resume["lieu"])
st.write("**Contrat :**", resume["contrat"])
st.write("**Expérience :**", f"{annees} ans" if annees else "non précisée")
st.write("**Tes compétences citées :**", ", ".join(resume["competences"]) or "aucune")
texte = lire_resumes().get(offre["id"])
if texte:
    st.markdown(texte)
else:
    st.info("Pas encore de résumé : voici le début de l'offre.")
    st.text(resume["missions"] or "(pas de description)")

with st.expander("Description complète"):
    st.text(offre.get("description") or "(pas de description)")