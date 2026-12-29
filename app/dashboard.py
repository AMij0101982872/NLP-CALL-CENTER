"""Tableau de bord Streamlit : transcription, courbe des sentiments, infos clés, résumé, chatbot.
Lancer : streamlit run app/dashboard.py"""
import html
import json
import sys
import tempfile
from pathlib import Path

import matplotlib.pyplot as plt
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.notebook_pipeline import RESULTS, ROOT, analyze_file, load_pipeline  # noqa: E402

AUDIO = ROOT / "data" / "call_center" / "audio"
ICONS = {"positif": "🟢", "neutre": "⚪", "négatif": "🔴"}

st.set_page_config(page_title="VoiceMind AI", page_icon="🎙️", layout="wide")
get_pipeline = st.cache_resource(show_spinner="Chargement du pipeline…")(load_pipeline)


def load_results() -> dict:
    """Appels déjà analysés : {identifiant: résultat}."""
    results = {}
    for path in sorted(RESULTS.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "turns" in data:                    # ignore les autres fichiers de résultats
            results[data["call_id"]] = data
    return results


def highlight(turn: dict) -> str:
    """Texte de la réplique avec ses entités surlignées."""
    out, cursor, text = [], 0, turn["text"]
    for e in turn["entities"]:
        out.append(html.escape(text[cursor:e["start"]]))
        out.append(f"<mark>{html.escape(text[e['start']:e['end']])} <small><b>{html.escape(e['label'])}</b></small></mark>")
        cursor = e["end"]
    return "".join(out) + html.escape(text[cursor:])


# --- Choix de l'appel ---
st.title("🎙️ VoiceMind AI : analyse des appels")
with st.sidebar:
    st.header("Appel")
    upload = st.file_uploader("Analyser un nouvel appel", type=["wav", "flac"])
    if upload and st.button("Analyser", type="primary"):
        with st.spinner("Transcription et analyse en cours (quelques minutes sur CPU)…"):
            pipeline = get_pipeline()
            with tempfile.TemporaryDirectory() as folder:
                tmp = Path(folder) / f"appel{Path(upload.name).suffix}"
                tmp.write_bytes(upload.getvalue())
                new = analyze_file(pipeline, tmp, call_id=Path(upload.name).stem)
            pipeline["save_result"](new)
            st.session_state["call"] = new["call_id"]
    results = load_results()
    if not results:
        st.info("Aucun appel analysé pour l'instant.")
        st.stop()
    call_id = st.selectbox("Appels déjà analysés", list(results), key="call")

result = results[call_id]
turns = result["turns"]
audio = AUDIO / f"{call_id}.wav"
if audio.exists():
    st.audio(str(audio))

# --- Vue d'ensemble ---
score = result["global_score"]
c1, c2, c3 = st.columns(3)
c1.metric("Score global du client", f"{score:+.2f}", help="De −1 (négatif) à +1 (positif) ; la fin de l'appel compte davantage")
c2.metric("Intention principale", result["main_intent"] or "non disponible")
c3.metric("Répliques", len(turns))
st.subheader("Résumé")
st.write(result["summary"])
for warning in result["warnings"]:
    st.caption(f"⚠️ {warning.split(' (')[0] if 'absent' in warning else warning}")

# --- Transcription et courbe ---
left, right = st.columns([3, 2])
with left:
    st.subheader("Transcription")
    for t in turns:
        details = " · ".join(x for x in [t["polarity"], t.get("emotion"), t.get("intent")] if x)
        st.markdown(f"{ICONS[t['polarity']]} **{t['speaker']}** <small>{t.get('start', 0):.0f} s · {html.escape(details)}</small>"
                    f"<br>{highlight(t)}", unsafe_allow_html=True)
with right:
    st.subheader("Sentiment au fil de l'appel")
    curve = result["sentiment_curve"]
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.plot(curve, color="grey", lw=1)
    for speaker, color in [("AGENT", "tab:blue"), ("CLIENT", "tab:red")]:
        xs = [i for i, t in enumerate(turns) if t["speaker"] == speaker]
        ax.scatter(xs, [curve[i] for i in xs], color=color, label=speaker.lower(), zorder=3)
    ax.axhline(0, color="black", lw=0.5)
    ax.set(ylim=(-1.1, 1.1), xlabel="réplique", ylabel="P(positif) − P(négatif)")
    ax.legend()
    st.pyplot(fig)
    plt.close(fig)

    st.subheader("Informations clés")
    entities = [{"entité": e["text"], "type": e["label"], "locuteur": t["speaker"]} for t in turns for e in t["entities"]]
    if entities:
        st.dataframe(entities, hide_index=True)
    else:
        st.write("Aucune entité détectée.")

# --- Chatbot ---
st.subheader("Poser une question sur l'appel")
question = st.text_input("Question", placeholder="Combien le client sera-t-il remboursé ?")
if question:
    with st.spinner("Recherche de la réponse…"):
        st.success(get_pipeline()["ask"](question, result))
    st.caption("Réponse extraite mot pour mot de l'appel : le modèle répond toujours, même si l'information est absente.")
