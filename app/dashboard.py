"""Tableau de bord Streamlit : transcription, courbe des sentiments, infos clés, résumé, chatbot.
Lancer : streamlit run app/dashboard.py  (depuis la racine du dépôt, pour lire le thème .streamlit/config.toml)

Pensé pour un public non spécialiste : chaque résultat est traduit en mots simples (« client mécontent »
plutôt que « −0,32 »), et les prédictions peu sûres sont signalées « à vérifier ».
Style sobre : thème sombre, cartes translucides, couleur seulement pour le sens (rouge = négatif, vert = positif,
orange = accent de la charte), apparition douce des cartes dans l'ordre de lecture."""
import html
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.notebook_pipeline import RESULTS, ROOT, analyze_file, load_pipeline  # noqa: E402

AUDIO = ROOT / "data" / "call_center" / "audio"

# --- Couleurs (accent orange de la charte de la soutenance) ---
ORANGE, GREEN, RED, BLUE, VIOLET, GOLD = "#F47230", "#2BC48A", "#F0566A", "#5B9DF5", "#A884F3", "#E8B64C"
TEXT, MUTED, LINE = "#ECECEF", "#8B8B96", "rgba(255,255,255,0.08)"
POLARITY = {"positif": GREEN, "neutre": MUTED, "négatif": RED}
ENTITY_TYPES = {  # étiquette du modèle → (nom lisible, couleur)
    "PER": ("Personne", BLUE), "ORG": ("Organisation", VIOLET), "LOC": ("Lieu", GREEN), "DATE": ("Date", ORANGE),
    "MONTANT": ("Montant", GOLD), "PRODUIT": ("Produit / contrat", "#E77FC0"), "MISC": ("Autre", MUTED),
}
CONFIDENCE_THRESHOLD = 0.7   # 06_2 : sous ce seuil, la réponse est envoyée à un humain (27 erreurs sur 30 interceptées)
# Questions factuelles : le modèle est extractif, il recopie un passage de l'appel (04_2)
SUGGESTIONS = ["Quelle est l'entreprise ?", "Comment s'appelle l'agent ?", "Quel montant est mentionné ?"]
# Score du modèle de questions-réponses (somme des logits début + fin) : sur c027, plus de 10 quand la réponse est
# dans l'appel, moins de 2 quand l'information est absente (montant, date). 04_2 : 15,0 en moyenne si exact, 11,1 si faux.
ANSWER_THRESHOLD = 5.0
EASE = "cubic-bezier(.22, 1, .36, 1)"   # courbe douce (expo-out)

st.set_page_config(page_title="VoiceMind AI", layout="wide")
get_pipeline = st.cache_resource(show_spinner="Chargement des modèles (une seule fois)…")(load_pipeline)

st.markdown(f"""<style>
html, body, .stApp, button, input, textarea {{ font-family: "Inter", "Segoe UI", system-ui, sans-serif; }}
.stApp {{ background: radial-gradient(1100px 520px at 12% -12%, #24170F 0%, #111113 60%) fixed; }}
.block-container {{ padding-top: 2.2rem; max-width: 1380px; }}
[data-testid="stSidebar"] {{ background: #151518; border-right: 1px solid {LINE}; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stToolbar"], [data-testid="stDecoration"] {{ display: none; }}
* {{ scroll-behavior: smooth; }}

/* Apparition : fondu + légère montée, dans l'ordre de lecture */
@keyframes vm-in {{ from {{ opacity: 0; transform: translateY(12px); }} to {{ opacity: 1; transform: none; }} }}
.vm-in {{ animation: vm-in .7s {EASE} both; }}

/* Cartes translucides */
.vm-glass, [class*="st-key-glass"] {{
  background: linear-gradient(180deg, rgba(255,255,255,.05), rgba(255,255,255,.022));
  border: 1px solid {LINE}; border-radius: 16px; backdrop-filter: blur(14px);
  box-shadow: 0 8px 28px rgba(0,0,0,.32); transition: border-color .3s {EASE}, transform .3s {EASE}; }}
[class*="st-key-glass"] {{ padding: 1.2rem 1.3rem; animation: vm-in .7s {EASE} both; }}
.st-key-glass-side {{ animation-delay: .08s !important; }}
.st-key-glass-tabs {{ animation-delay: .24s !important; }}
.vm-glass {{ padding: .95rem 1.05rem; }}
.vm-glass:hover {{ border-color: rgba(255,255,255,.16); transform: translateY(-2px); }}

/* Typographie */
.vm-brand {{ display: flex; align-items: center; gap: .75rem; margin: .2rem 0 1.6rem; }}
.vm-mono {{ width: 34px; height: 34px; border-radius: 9px; background: {ORANGE}; color: #111;
           display: grid; place-items: center; font-weight: 800; font-size: .8rem; letter-spacing: .02em; }}
.vm-eyebrow {{ color: {MUTED}; font-size: .72rem; font-weight: 600; text-transform: uppercase; letter-spacing: .09em; }}
.vm-crumb {{ color: {MUTED}; font-size: .85rem; }}
.vm-title {{ font-size: 1.9rem; font-weight: 700; color: {TEXT}; margin: .15rem 0; letter-spacing: -.025em; }}
.vm-big {{ font-size: 1.9rem; font-weight: 700; letter-spacing: -.025em; white-space: nowrap; }}
.vm-value {{ font-size: 1.15rem; font-weight: 650; color: {TEXT}; margin: .3rem 0 .45rem; white-space: nowrap;
            overflow: hidden; text-overflow: ellipsis; }}
.vm-sub {{ color: {MUTED}; font-size: .8rem; }}
.vm-stat {{ min-height: 118px; }}
.vm-dot {{ display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: .45rem; vertical-align: middle; }}
.vm-tag {{ display: inline-block; font-size: .7rem; font-weight: 600; padding: .14rem .55rem; border-radius: 6px;
          margin: .35rem .3rem 0 0; border: 1px solid; white-space: nowrap; }}

/* Jauge d'humeur */
.vm-gauge {{ position: relative; height: 6px; border-radius: 3px; margin: .9rem 0 .2rem;
            background: linear-gradient(90deg, {RED}, #3A3A42 50%, {GREEN}); }}
.vm-gauge span {{ position: absolute; top: -5px; width: 3px; height: 16px; background: {TEXT}; border-radius: 2px;
                 animation: vm-in 1s {EASE} .3s both; }}
.vm-scale {{ display: flex; justify-content: space-between; color: {MUTED}; font-size: .7rem; }}

/* Liste « À regarder » */
.vm-item {{ display: flex; gap: .8rem; padding: .7rem .1rem; border-top: 1px solid {LINE}; transition: background .25s {EASE}; }}
.vm-item:hover {{ background: rgba(255,255,255,.025); }}
.vm-bar {{ width: 3px; border-radius: 2px; flex: none; }}
.vm-item .vm-text {{ flex: 1; min-width: 0; }}
.vm-item .vm-quote-line {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: {MUTED}; font-size: .8rem; }}
.vm-summary {{ border-left: 2px solid {ORANGE}; padding: .15rem 0 .15rem .9rem; color: #D2D2D8; line-height: 1.55; font-size: .92rem; }}

/* Conversation */
.vm-row {{ display: flex; margin: .55rem 0; }}
.vm-row.client {{ justify-content: flex-end; }}
.vm-bubble {{ max-width: 74%; padding: .7rem 1rem; border-radius: 14px; background: rgba(255,255,255,.04);
             border: 1px solid {LINE}; transition: border-color .3s {EASE}; }}
.vm-bubble:hover {{ border-color: rgba(255,255,255,.18); }}
.vm-row.client .vm-bubble {{ background: rgba(244,114,48,.07); }}
.vm-who {{ font-size: .68rem; font-weight: 700; letter-spacing: .08em; color: {MUTED}; margin-bottom: .25rem; }}
.vm-quote {{ border-left: 2px solid {RED}; padding: .35rem .9rem; color: #D2D2D8; }}
mark {{ border-radius: 3px; padding: 0 .18rem; color: {TEXT}; }}

/* Chatbot */
.vm-q {{ color: {TEXT}; font-weight: 600; margin-top: 1rem; }}
.vm-a {{ border-left: 2px solid {ORANGE}; padding: .3rem .9rem; margin-top: .35rem; color: #D2D2D8; }}
.vm-source {{ margin-top: .45rem; padding: .5rem .75rem; border-radius: 8px; background: rgba(255,255,255,.035);
             color: #C8C8CF; font-size: .88rem; }}

/* Onglets et boutons */
.stTabs [data-baseweb="tab-list"] {{ gap: .25rem; border-bottom: 1px solid {LINE}; }}
.stTabs [data-baseweb="tab"] {{ border-radius: 8px 8px 0 0; padding: .45rem 1rem; transition: color .25s {EASE}; }}
.stTabs [data-baseweb="tab-highlight"] {{ background: {ORANGE}; transition: all .35s {EASE}; }}
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {{
  border-radius: 10px; transition: all .25s {EASE}; }}
.stButton button:hover, .stDownloadButton button:hover {{ transform: translateY(-1px); }}
</style>""", unsafe_allow_html=True)


def load_results() -> dict:
    """Appels déjà analysés : {identifiant: résultat}."""
    results = {}
    for path in sorted(RESULTS.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "turns" in data:                    # ignore les autres fichiers de résultats
            results[data["call_id"]] = data
    return results


def mood(score: float) -> tuple[str, str]:
    """Score global (−1 à +1) → (phrase simple, couleur)."""
    if score <= -0.2:
        return "Client mécontent", RED
    if score >= 0.2:
        return "Client satisfait", GREEN
    return "Client plutôt neutre", TEXT


def confidence(turn: dict) -> float:
    """Confiance de la polarité : probabilité de la classe prédite."""
    return max(turn.get("polarity_scores", {}).values(), default=1.0)


def tag(text: str, color: str = MUTED) -> str:
    return (f'<span class="vm-tag" style="color:{color};border-color:{color}55;background:{color}14">'
            f'{html.escape(text)}</span>')


def dot(color: str) -> str:
    return f'<span class="vm-dot" style="background:{color}"></span>'


def highlight(turn: dict) -> str:
    """Texte de la réplique avec ses entités surlignées dans la couleur de leur type."""
    out, cursor, text = [], 0, turn["text"]
    for e in sorted(turn["entities"], key=lambda e: e["start"]):
        if e["start"] < cursor:                # chevauchement : on garde la première entité
            continue
        name, color = ENTITY_TYPES.get(e["label"], (e["label"], MUTED))
        out.append(html.escape(text[cursor:e["start"]]))
        out.append(f'<mark style="background:{color}30;border-bottom:1px solid {color}" title="{name}">'
                   f'{html.escape(text[e["start"]:e["end"]])}</mark>')
        cursor = e["end"]
    return "".join(out) + html.escape(text[cursor:])


def stat(label: str, value: str, badge: str, delay: float) -> str:
    """Petite carte de chiffre clé, sous la courbe."""
    return (f'<div class="vm-glass vm-stat vm-in" style="animation-delay:{delay:.2f}s" title="{value}">'
            f'<div class="vm-eyebrow">{label}</div><div class="vm-value">{value}</div>{badge}</div>')


def bubble(t: dict, k: int) -> str:
    """Une réplique en bulle de discussion : agent à gauche, client à droite."""
    color = POLARITY.get(t["polarity"], MUTED)
    side = "client" if t["speaker"] == "CLIENT" else "agent"
    when = f' · {t["start"]:.0f} s' if t.get("start") is not None else ""
    tags = [tag(t["polarity"], color)]
    if t.get("emotion") and t["emotion"] != "neutre":
        tags.append(tag(t["emotion"], ORANGE))
    if t.get("intent"):
        tags.append(tag(t["intent"], BLUE))
    if confidence(t) < CONFIDENCE_THRESHOLD:
        tags.append(tag("à vérifier", GOLD))
    return (f'<div class="vm-row {side} vm-in" style="animation-delay:{0.035 * k:.2f}s"><div class="vm-bubble">'
            f'<div class="vm-who">{dot(color)}{t["speaker"]}{when}</div>{highlight(t)}<div>{"".join(tags)}</div></div></div>')


def to_review(turns: list[dict], curve: list[float]) -> list[str]:
    """« À regarder » : répliques client négatives et prédictions peu sûres, les plus urgentes d'abord."""
    items = []
    for i, t in enumerate(turns):
        unsure = confidence(t) < CONFIDENCE_THRESHOLD
        angry = t["speaker"] == "CLIENT" and t["polarity"] == "négatif"
        if not (unsure or angry):
            continue
        color, title = (RED, "Client mécontent") if angry else (GOLD, "Prédiction incertaine")
        items.append((curve[i] if angry else 0,
                      f'<div class="vm-item"><div class="vm-bar" style="background:{color}"></div><div class="vm-text">'
                      f'<div style="display:flex;justify-content:space-between"><b>{title}</b>'
                      f'<span class="vm-sub">réplique {i + 1} · {confidence(t):.0%}</span></div>'
                      f'<div class="vm-quote-line">« {html.escape(t["text"])} »</div></div></div>'))
    return [html_item for _, html_item in sorted(items, key=lambda x: x[0])][:5]


def ask(question: str, turns: list[dict]) -> dict:
    """Réponse extractive + réplique d'où elle vient ; `found` est faux si le modèle est trop peu sûr."""
    ns = get_pipeline()
    context = ns["format_conversation"](turns)            # une ligne par réplique : « Agent : … »
    pred = ns["answer"](question, context)
    line = min(context[:pred["start"]].count("\n"), len(turns) - 1)        # réplique qui contient la réponse
    start_in_line = pred["start"] - (context.rfind("\n", 0, pred["start"]) + 1)
    label = context.split("\n")[line].find(" : ") + 3                     # longueur de « Agent : »
    offset = start_in_line - label                                        # position dans le texte de la réplique
    return {"question": question, "answer": pred["answer"], "score": pred["score"], "line": line,
            "offset": offset, "found": pred["score"] >= ANSWER_THRESHOLD}


def answer_html(item: dict, turns: list[dict]) -> str:
    """Une question et sa réponse, avec la réplique source et la réponse surlignée dedans."""
    q = f'<div class="vm-q">{html.escape(item["question"])}</div>'
    if not item["found"]:
        return (f'<div class="vm-in">{q}<div class="vm-a" style="border-color:{MUTED}">Je ne trouve pas cette '
                f'information dans l\'appel.<div class="vm-sub">score {item["score"]:.1f}, sous le seuil de '
                f'{ANSWER_THRESHOLD:.0f}</div></div></div>')
    turn = turns[item["line"]]
    text, a, i = turn["text"], item["answer"], item["offset"]
    if text[i:i + len(a)] != a:                          # repli si le décalage ne tombe pas juste
        i = text.find(a)
    source = (html.escape(text[:i]) + f'<mark style="background:{ORANGE}33;border-bottom:1px solid {ORANGE}">'
              f'{html.escape(a)}</mark>' + html.escape(text[i + len(a):])) if i >= 0 else html.escape(text)
    who = "le client" if turn["speaker"] == "CLIENT" else "l'agent"
    return (f'<div class="vm-in">{q}<div class="vm-a"><span style="font-size:1.05rem;color:{TEXT}">{html.escape(a)}</span>'
            f'<div class="vm-sub" style="margin-top:.35rem">dit par {who} · réplique {item["line"] + 1} · '
            f'score {item["score"]:.1f}</div><div class="vm-source">« {source} »</div></div></div>')


def mood_chart(turns: list[dict], curve: list[float]) -> go.Figure:
    """Humeur réplique par réplique, en aire orange : au-dessus de 0 = positif, en dessous = négatif."""
    x = list(range(1, len(curve) + 1))
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=curve, mode="lines", line=dict(color=ORANGE, width=2.5, shape="spline", smoothing=1),
                             fill="tozeroy", fillcolor="rgba(244,114,48,0.12)", hoverinfo="skip", showlegend=False))
    for speaker, name, color in [("AGENT", "Agent", BLUE), ("CLIENT", "Client", ORANGE)]:
        idx = [i for i, t in enumerate(turns) if t["speaker"] == speaker]
        fig.add_trace(go.Scatter(
            x=[i + 1 for i in idx], y=[curve[i] for i in idx], mode="markers", name=name,
            marker=dict(size=9, color=color, line=dict(color="#111113", width=2)),
            text=[html.escape(turns[i]["text"][:90]) for i in idx],
            hovertemplate="<b>Réplique %{x}</b><br>%{text}<br>humeur %{y:+.2f}<extra></extra>"))
    fig.update_layout(height=250, margin=dict(l=0, r=0, t=8, b=0), plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, Segoe UI, sans-serif", color=MUTED, size=12),
                      legend=dict(orientation="h", y=1.14, x=1, xanchor="right", bgcolor="rgba(0,0,0,0)"),
                      hoverlabel=dict(bgcolor="#1E1E22", bordercolor="#333", font_color=TEXT),
                      transition=dict(duration=500, easing="cubic-in-out"),
                      xaxis=dict(title=None, dtick=1, showgrid=False, zeroline=False),
                      yaxis=dict(range=[-1.05, 1.05], tickvals=[-1, 0, 1], ticktext=["négatif", "neutre", "positif"],
                                 gridcolor="rgba(255,255,255,0.05)", zeroline=True, zerolinecolor="rgba(255,255,255,0.18)"))
    return fig


# --- Barre latérale : choisir ou analyser un appel ---
with st.sidebar:
    st.markdown('<div class="vm-brand"><div class="vm-mono">VM</div><div><b>VoiceMind AI</b>'
                '<div class="vm-sub">Analyse des appels</div></div></div>', unsafe_allow_html=True)
    results = load_results()
    if "new_call" in st.session_state:        # appel qui vient d'être analysé : on le sélectionne
        st.session_state["call"] = st.session_state.pop("new_call")
    if results:
        st.markdown('<div class="vm-eyebrow">Appels analysés</div>', unsafe_allow_html=True)
        call_id = st.selectbox("Appels analysés", list(results), key="call", label_visibility="collapsed",
                               format_func=lambda c: f"{c} — {results[c].get('main_intent') or 'motif inconnu'}")
    st.markdown('<div class="vm-eyebrow" style="margin-top:1.4rem">Nouvel enregistrement</div>', unsafe_allow_html=True)
    upload = st.file_uploader("Fichier audio (wav, flac)", type=["wav", "flac"], label_visibility="collapsed")
    if upload and st.button("Analyser l'appel", type="primary", width="stretch"):
        with st.spinner("Transcription puis analyse (quelques minutes sur CPU)…"):
            pipeline = get_pipeline()
            with tempfile.TemporaryDirectory() as folder:
                tmp = Path(folder) / f"appel{Path(upload.name).suffix}"
                tmp.write_bytes(upload.getvalue())
                new = analyze_file(pipeline, tmp, call_id=Path(upload.name).stem)
            pipeline["save_result"](new)
        st.session_state["new_call"] = new["call_id"]
        st.rerun()
    st.markdown(f'<div class="vm-eyebrow" style="margin-top:1.6rem">Lecture</div>'
                f'<div class="vm-sub" style="line-height:1.9">{dot(GREEN)}positif<br>{dot(MUTED)}neutre<br>{dot(RED)}négatif<br>'
                f'{dot(GOLD)}à vérifier : confiance du modèle &lt; {CONFIDENCE_THRESHOLD:.0%}<br>'
                f'Texte surligné : information clé</div>', unsafe_allow_html=True)

if not results:
    st.markdown('<div class="vm-title">Aucun appel analysé</div>'
                '<div class="vm-crumb">Déposez un fichier audio dans la barre latérale pour commencer.</div>',
                unsafe_allow_html=True)
    st.stop()

result = results[call_id]
turns = result["turns"]
curve = result["sentiment_curve"]
client_turns = [i for i, t in enumerate(turns) if t["speaker"] == "CLIENT"]
entities = [(e, t["speaker"]) for t in turns for e in t["entities"]]
score = result["global_score"]
verdict, color = mood(score)
to_check = sum(confidence(t) < CONFIDENCE_THRESHOLD for t in turns)
intent_conf = [turns[i]["confidence"] for i in client_turns if turns[i].get("intent") == result["main_intent"]
               and "confidence" in turns[i]]

# --- En-tête ---
head, actions = st.columns([4, 1], vertical_alignment="bottom")
head.markdown(f'<div class="vm-in"><div class="vm-crumb">Appels / {html.escape(call_id)}</div>'
              f'<div class="vm-title">Analyse de l\'appel</div>'
              f'<div class="vm-crumb">{len(turns)} répliques · {len(client_turns)} du client · '
              f'motif : {html.escape(result["main_intent"] or "non détecté")} · {len(entities)} informations clés</div></div>',
              unsafe_allow_html=True)
actions.download_button("Exporter en JSON", json.dumps(result, ensure_ascii=False, indent=2),
                        file_name=f"{call_id}.json", mime="application/json", width="stretch")
audio = AUDIO / f"{call_id}.wav"
if audio.exists():
    st.audio(str(audio))

# --- Corps : courbe + chiffres à gauche, « À regarder » à droite ---
main, side = st.columns([2.1, 1], gap="medium")
with main:
    with st.container(key="glass-main"):
        position = (score + 1) / 2 * 100
        st.markdown(f'<div class="vm-eyebrow">Humeur du client</div>'
                    f'<div style="margin-top:.2rem">'
                    f'<div class="vm-big" style="color:{color}">{verdict}</div>'
                    f'<span class="vm-sub">score {score:+.2f} sur une échelle de −1 à +1 · la fin de l\'appel compte davantage</span></div>'
                    f'<div class="vm-gauge"><span style="left:calc({position:.0f}% - 1px)"></span></div>'
                    f'<div class="vm-scale"><span>négatif</span><span>neutre</span><span>positif</span></div>',
                    unsafe_allow_html=True)
        st.plotly_chart(mood_chart(turns, curve), width="stretch", config={"displayModeBar": False})
        types = sorted({ENTITY_TYPES.get(e["label"], (e["label"],))[0] for e, _ in entities})
        cards = [
            ("Motif", html.escape(result["main_intent"] or "—"),
             tag(f"confiance {max(intent_conf):.0%}", BLUE) if intent_conf else tag("non disponible")),
            ("Répliques", str(len(turns)), tag(f"{len(client_turns)} client · {len(turns) - len(client_turns)} agent", ORANGE)),
            ("Infos clés", str(len(entities)), tag(", ".join(types[:2]) or "aucune", VIOLET)),
            ("À vérifier", str(to_check), tag("aucune hésitation", GREEN) if not to_check else tag("incertain", GOLD)),
        ]
        for k, (col, (label, value, badge)) in enumerate(zip(st.columns(4), cards)):
            col.markdown(stat(label, value, badge, 0.14 + 0.05 * k), unsafe_allow_html=True)

with side:
    with st.container(key="glass-side"):
        review = to_review(turns, curve)
        st.markdown(f'<div style="display:flex;justify-content:space-between;align-items:baseline">'
                    f'<b style="color:{TEXT}">À regarder</b><span class="vm-sub">{len(review)} point(s)</span></div>'
                    f'<div style="margin-top:.5rem">'
                    + ("".join(review) or '<div class="vm-sub">Rien à signaler.</div>') + '</div>'
                    f'<div style="margin-top:1.3rem"><b style="color:{TEXT}">Résumé</b></div>'
                    f'<div class="vm-summary" style="margin-top:.5rem">{html.escape(result["summary"])}</div>',
                    unsafe_allow_html=True)

# --- Onglets : conversation, informations clés, chatbot ---
st.write("")
with st.container(key="glass-tabs"):
    tab_talk, tab_info, tab_ask = st.tabs(["Conversation", "Informations clés", "Questions sur l'appel"])

    with tab_talk:
        st.markdown("".join(bubble(t, k) for k, t in enumerate(turns)), unsafe_allow_html=True)
        if client_turns:
            worst = min(client_turns, key=lambda i: curve[i])
            if curve[worst] < 0:
                st.markdown(f'<div class="vm-eyebrow" style="margin-top:1.2rem">Moment le plus tendu · réplique {worst + 1}</div>'
                            f'<div class="vm-quote" style="margin-top:.4rem">« {html.escape(turns[worst]["text"])} »</div>',
                            unsafe_allow_html=True)

    with tab_info:
        if not entities:
            st.markdown('<div class="vm-sub">Aucune information clé détectée dans cet appel.</div>', unsafe_allow_html=True)
        else:
            groups = defaultdict(list)
            for e, speaker in entities:
                groups[e["label"]].append((e["text"], speaker))
            columns = st.columns(min(3, len(groups)))
            for k, (label, items) in enumerate(sorted(groups.items())):
                name, color = ENTITY_TYPES.get(label, (label, MUTED))
                rows = "".join(f'<div style="padding:.2rem 0;color:{TEXT}">{html.escape(text)} '
                               f'<span class="vm-sub">· {speaker.lower()}</span></div>' for text, speaker in dict.fromkeys(items))
                columns[k % len(columns)].markdown(
                    f'<div class="vm-glass vm-in" style="margin-bottom:1rem;animation-delay:{0.05 * k:.2f}s">'
                    f'<div class="vm-eyebrow">{dot(color)}{name}</div><div style="margin-top:.4rem">{rows}</div></div>',
                    unsafe_allow_html=True)

    with tab_ask:
        st.markdown('<div class="vm-sub" style="margin-bottom:.6rem">Le modèle recopie le passage de l\'appel qui '
                    'répond le mieux : posez des questions factuelles (qui, quoi, combien, quand). '
                    'S\'il n\'est pas assez sûr, il le dit.</div>', unsafe_allow_html=True)
        history = st.session_state.setdefault("history", {}).setdefault(call_id, [])
        picked = None
        for col, suggestion in zip(st.columns(len(SUGGESTIONS)), SUGGESTIONS):
            if col.button(suggestion, width="stretch"):
                picked = suggestion
        with st.form("ask", clear_on_submit=True, border=False):
            ask_col, send_col = st.columns([5, 1], vertical_alignment="bottom")
            typed = ask_col.text_input("Votre question", placeholder="Combien le client sera-t-il remboursé ?")
            sent = send_col.form_submit_button("Demander", type="primary", width="stretch")
        question = picked or (typed if sent and typed.strip() else None)
        if question:
            with st.spinner("Recherche de la réponse dans l'appel…"):
                history.append(ask(question, turns))
        st.markdown("".join(answer_html(item, turns) for item in reversed(history)), unsafe_allow_html=True)

# --- Détails techniques, repliés ---
with st.expander("Détails techniques"):
    st.markdown("- **Sentiment** : CamemBERT fine-tuné (F1 macro 0,83 sur nos appels de test).\n"
                "- **Motif** : CamemBERT fine-tuné avec perte pondérée (F1 macro 0,57).\n"
                "- **Informations clés** : CamemBERT-NER, plus une expression régulière pour les montants.\n"
                "- **Résumé** : BARThez. **Questions** : CamemBERT questions-réponses (extractif).")
    for warning in result["warnings"]:
        st.caption(warning.split(" (")[0] if "absent" in warning else warning)

# --- Préchargement du chatbot, une fois la page affichée : la première question répond alors tout de suite ---
if "qa_ready" not in st.session_state:
    with st.spinner("Préparation du chatbot (une seule fois, environ 1 minute)…"):
        get_pipeline()["answer"]("Quelle est l'entreprise ?", "Agent : bonjour.")
    st.session_state["qa_ready"] = True
