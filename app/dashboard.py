"""Tableau de bord Streamlit de VoiceMind AI, pensé pour un superviseur de centre d'appels :
repérer vite les clients mécontents, les motifs d'appel et les appels à traiter en priorité.
Lancer : streamlit run app/dashboard.py  (depuis la racine du dépôt, pour lire le thème .streamlit/config.toml)

Tout est réel : les résultats viennent du pipeline (notebooks 05_1, via app/notebook_pipeline.py), les scores des
modèles viennent des notebooks d'évaluation. Rien n'est inventé : une donnée absente est signalée comme absente.
Pages : vue d'ensemble · conversations · détail d'un appel · importer un audio · assistant · modèles."""
import csv
import html
import json
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import soundfile as sf
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.notebook_pipeline import RESULTS, ROOT, analyze_file, load_pipeline  # noqa: E402

AUDIO = ROOT / "data" / "call_center" / "audio"
CALLS = ROOT / "data" / "call_center" / "calls.jsonl"
RUNS = ROOT / "checkpoints" / "runs"
TABLE_06_1 = ROOT / "reports" / "tableaux" / "06_1_resultats.csv"

# --- Identité : couleurs (aussi en variables CSS), le vert / gris / rouge sont réservés aux sentiments ---
ACCENT = "#F47230"
POS, NEU, NEG = "#2BC48A", "#8B8B96", "#F0566A"
INFO, VIOLET, GOLD = "#5B9DF5", "#A884F3", "#E8B64C"
TEXT, MUTED, LINE = "#ECECEF", "#8B8B96", "rgba(255,255,255,0.08)"
POLARITY = {"positif": POS, "neutre": NEU, "négatif": NEG}
ENTITY_TYPES = {  # étiquette du modèle → (nom lisible, couleur)
    "PER": ("Personne", INFO), "ORG": ("Organisation", VIOLET), "LOC": ("Lieu", "#4FC3C7"), "DATE": ("Date", ACCENT),
    "MONTANT": ("Montant", GOLD), "PRODUIT": ("Produit / contrat", "#E77FC0"), "MISC": ("Autre", MUTED),
}
CONFIDENCE_THRESHOLD = 0.7   # 06_2 : sous ce seuil, la réponse est envoyée à un humain (27 erreurs sur 30 interceptées)
ANSWER_THRESHOLD = 5.0       # questions-réponses : > 10 si la réponse est dans l'appel, < 2 si absente (c027, 04_2)
NEGATIVE_SCORE = -0.2        # en dessous : « client mécontent », appel à traiter en priorité
SUGGESTIONS = ["Quelle est l'entreprise ?", "Comment s'appelle l'agent ?", "Quel montant est mentionné ?"]
PAGES = ["Vue d'ensemble", "Conversations", "Détail d'un appel", "Importer un audio", "Assistant", "Modèles"]
# Action recommandée : règle simple (motif → action), pas un modèle ; renforcée si le client est mécontent
ACTIONS = {
    "réclamation": "Vérifier la réclamation et rappeler le client avec une solution",
    "remboursement": "Contrôler le remboursement promis et confirmer le délai au client",
    "résiliation": "Transmettre au service fidélisation avant la résiliation",
    "panne": "Ouvrir un ticket technique et suivre l'intervention",
    "suivi de commande": "Vérifier l'état de la commande auprès du transporteur",
    "modification": "Contrôler que la modification a bien été enregistrée",
    "demande d'information": "Aucune action : demande d'information traitée",
    "identification": "Aucune action : identification seulement",
    "salutation": "Aucune action particulière",
}
EASE = "cubic-bezier(.22, 1, .36, 1)"

st.set_page_config(page_title="VoiceMind AI", layout="wide")
get_pipeline = st.cache_resource(show_spinner="Chargement des modèles (une seule fois)…")(load_pipeline)

ROOT_VARS = f""":root {{
  --vm-bg: #111113; --vm-surface: rgba(255,255,255,.045); --vm-surface-2: rgba(255,255,255,.022);
  --vm-line: {LINE}; --vm-line-strong: rgba(255,255,255,.16); --vm-text: {TEXT}; --vm-muted: {MUTED};
  --vm-accent: {ACCENT}; --vm-accent-soft: rgba(244,114,48,.14); --vm-pos: {POS}; --vm-neu: {NEU}; --vm-neg: {NEG};
  --vm-radius-sm: 8px; --vm-radius: 12px; --vm-radius-lg: 18px;
  --vm-shadow: 0 10px 30px rgba(0,0,0,.35); --vm-ease: {EASE};
  --vm-serif: "Fraunces", Cambria, Georgia, "Times New Roman", serif;
  --vm-sans: "Inter", "Segoe UI", system-ui, sans-serif; }}"""

CSS = """
html, body, .stApp, button, input, textarea { font-family: var(--vm-sans); }
.stApp { background: radial-gradient(900px 480px at 18% -14%, rgba(244,114,48,.20), transparent 70%),
                     radial-gradient(700px 420px at 92% -20%, rgba(91,157,245,.10), transparent 70%), var(--vm-bg) fixed; }
.block-container { padding-top: 1.4rem; max-width: 1420px; }
[data-testid="stSidebar"] { background: #141417; border-right: 1px solid var(--vm-line); }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"], [data-testid="stDecoration"] { display: none; }

/* Animations : page qui apparaît en fondu avec un léger flou, cartes en cascade */
@keyframes vm-page { from { opacity: 0; filter: blur(6px); transform: translateY(8px); } to { opacity: 1; filter: none; transform: none; } }
@keyframes vm-in { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
@keyframes vm-wave { 0%, 100% { transform: scaleY(.45); } 50% { transform: scaleY(1); } }
.vm-page { animation: vm-page .55s var(--vm-ease) both; }
.vm-in { animation: vm-in .65s var(--vm-ease) both; }

/* Cartes translucides */
.vm-card, [class*="st-key-card"] { background: linear-gradient(180deg, var(--vm-surface), var(--vm-surface-2));
  border: 1px solid var(--vm-line); border-radius: var(--vm-radius-lg); box-shadow: var(--vm-shadow);
  backdrop-filter: blur(14px); transition: border-color .3s var(--vm-ease), transform .3s var(--vm-ease); }
[class*="st-key-card"] { padding: 1.15rem 1.25rem; animation: vm-page .6s var(--vm-ease) both; }
.vm-card { padding: 1rem 1.1rem; }
.vm-card:hover { border-color: var(--vm-line-strong); transform: translateY(-2px); }
.st-key-card-b { animation-delay: .06s !important; } .st-key-card-c { animation-delay: .12s !important; }
.st-key-card-d { animation-delay: .18s !important; }

/* Typographie */
.vm-h1 { font-family: var(--vm-serif); font-size: 2.1rem; font-weight: 600; color: var(--vm-text); letter-spacing: -.01em; margin: .1rem 0; }
.vm-h2 { font-family: var(--vm-serif); font-size: 1.2rem; font-weight: 600; color: var(--vm-text); margin: 0 0 .2rem; }
.vm-eyebrow { color: var(--vm-muted); font-size: .7rem; font-weight: 600; text-transform: uppercase; letter-spacing: .09em; }
.vm-crumb { color: var(--vm-muted); font-size: .82rem; }
.vm-crumb b { color: var(--vm-text); font-weight: 500; }
.vm-sub { color: var(--vm-muted); font-size: .8rem; }
.vm-kpi { font-family: var(--vm-serif); font-size: 2rem; font-weight: 600; color: var(--vm-text); margin: .25rem 0 .1rem; }
.vm-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: .45rem; vertical-align: middle; }
.vm-tag { display: inline-block; font-size: .7rem; font-weight: 600; padding: .14rem .55rem; border-radius: 6px;
  margin: .3rem .3rem 0 0; border: 1px solid; white-space: nowrap; }
.vm-badge { display: inline-flex; align-items: center; gap: .4rem; font-size: .72rem; font-weight: 600; padding: .3rem .7rem;
  border-radius: 999px; border: 1px solid var(--vm-line-strong); color: var(--vm-text); background: var(--vm-surface); }
.vm-pill { display: inline-block; min-width: 1.4rem; text-align: center; font-size: .68rem; font-weight: 700;
  padding: .05rem .4rem; border-radius: 999px; background: var(--vm-accent); color: #111; }

/* Marque : l'onde sonore */
.vm-brand { display: flex; align-items: center; gap: .7rem; margin: .1rem 0 1.1rem; }
.vm-logo { width: 36px; height: 36px; border-radius: 10px; display: flex; align-items: center; justify-content: center;
  gap: 2px; background: linear-gradient(135deg, var(--vm-accent), #C9501A); box-shadow: 0 6px 18px rgba(244,114,48,.35); }
.vm-logo i { display: block; width: 3px; border-radius: 2px; background: #111; animation: vm-wave 1.4s ease-in-out infinite; }
.vm-wave-deco { display: flex; align-items: center; gap: 3px; height: 32px; flex: none; }
.vm-wave-deco i { display: block; width: 3px; border-radius: 2px; background: var(--vm-accent); opacity: .55; }

/* Menu (barre latérale) : boutons radio transformés en navigation, indicateur actif animé */
[data-testid="stSidebar"] [role="radiogroup"] { gap: .1rem; width: 100%; }
[data-testid="stSidebar"] [data-testid="stRadioOption"] { position: relative; width: 100%; padding: .5rem .8rem; margin: 0;
  border-radius: var(--vm-radius); cursor: pointer; transition: background .3s var(--vm-ease); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]::before { content: ""; position: absolute; left: 0; top: 50%;
  width: 3px; height: 0; border-radius: 2px; background: var(--vm-accent); transform: translateY(-50%);
  transition: height .35s var(--vm-ease); }
[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover { background: rgba(255,255,255,.045); }
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child { display: none; }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] { background: var(--vm-accent-soft); }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"]::before { height: 60%; }
[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p { color: var(--vm-accent); font-weight: 600; }
.vm-profile { display: flex; align-items: center; gap: .65rem; padding: .7rem; border-radius: var(--vm-radius);
  border: 1px solid var(--vm-line); background: var(--vm-surface-2); margin-top: 1.2rem; }
.vm-avatar { width: 32px; height: 32px; border-radius: 50%; display: grid; place-items: center; font-size: .72rem;
  font-weight: 700; background: #2A2A31; color: var(--vm-text); }

/* Listes, bulles, assistant */
.vm-item { display: flex; gap: .8rem; align-items: center; padding: .55rem .1rem; transition: background .25s var(--vm-ease); }
.vm-item:hover { background: rgba(255,255,255,.025); }
.vm-bar { width: 3px; align-self: stretch; border-radius: 2px; flex: none; }
.vm-ellipsis { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.vm-row { display: flex; margin: .5rem 0; }
.vm-row.client { justify-content: flex-end; }
.vm-bubble { max-width: 76%; padding: .65rem .95rem; border-radius: 14px; background: rgba(255,255,255,.04);
  border: 1px solid var(--vm-line); transition: border-color .3s var(--vm-ease); }
.vm-bubble:hover { border-color: var(--vm-line-strong); }
.vm-row.client .vm-bubble { background: rgba(244,114,48,.07); }
.vm-who { font-size: .66rem; font-weight: 700; letter-spacing: .08em; color: var(--vm-muted); margin-bottom: .25rem; }
.vm-summary { border-left: 2px solid var(--vm-accent); padding: .1rem 0 .1rem .85rem; color: #D2D2D8; line-height: 1.55; font-size: .92rem; }
.vm-q { color: var(--vm-text); font-weight: 600; margin-top: 1rem; }
.vm-a { border-left: 2px solid var(--vm-accent); padding: .3rem .9rem; margin-top: .35rem; color: #D2D2D8; }
.vm-source { margin-top: .45rem; padding: .5rem .75rem; border-radius: var(--vm-radius-sm); background: rgba(255,255,255,.035);
  color: #C8C8CF; font-size: .88rem; }
.vm-flow { display: flex; flex-wrap: wrap; align-items: center; gap: .45rem; }
.vm-step { padding: .55rem .8rem; border-radius: var(--vm-radius); border: 1px solid var(--vm-line); background: var(--vm-surface);
  font-size: .82rem; color: var(--vm-text); }
.vm-step small { display: block; color: var(--vm-muted); font-size: .68rem; }
.vm-arrow { color: var(--vm-muted); }
mark { border-radius: 3px; padding: 0 .18rem; color: var(--vm-text); }

/* Boutons, champs */
.stButton button, .stDownloadButton button, [data-testid="stFormSubmitButton"] button {
  border-radius: var(--vm-radius); transition: all .25s var(--vm-ease); }
.stButton button:hover, .stDownloadButton button:hover { transform: translateY(-1px); border-color: var(--vm-accent); }
[data-testid="stFileUploaderDropzone"] { border-radius: var(--vm-radius-lg); border: 1px dashed var(--vm-line-strong); }
"""
st.markdown(f"<style>{ROOT_VARS}{CSS}</style>", unsafe_allow_html=True)


# ============================== Données ==============================

@st.cache_data
def call_metadata() -> dict:
    """Domaine et scénario des appels du jeu synthétique (absents pour un audio importé)."""
    if not CALLS.exists():
        return {}
    with open(CALLS, encoding="utf-8") as f:
        return {c["call_id"]: {"domaine": c["domain"], "scénario": c["scenario"]} for c in map(json.loads, f)}


def load_results() -> dict:
    """Appels déjà analysés par le pipeline : {identifiant: résultat}."""
    results = {}
    for path in sorted(RESULTS.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if "turns" in data:                    # ignore les autres fichiers de résultats
            results[data["call_id"]] = data
    return results


def mood(score: float) -> tuple[str, str]:
    """Score global (−1 à +1) → (libellé, couleur de sentiment)."""
    if score <= NEGATIVE_SCORE:
        return "Mécontent", NEG
    if score >= 0.2:
        return "Satisfait", POS
    return "Neutre", NEU


def confidence(turn: dict) -> float:
    """Confiance de la polarité : probabilité de la classe prédite."""
    return max(turn.get("polarity_scores", {}).values(), default=1.0)


def duration(result: dict) -> float | None:
    """Durée en secondes, seulement si l'appel vient d'un audio (horodatages Whisper)."""
    ends = [t.get("end") for t in result["turns"] if t.get("end") is not None]
    return max(ends) if ends else None


def action(result: dict) -> str:
    text = ACTIONS.get(result.get("main_intent") or "", "Écouter l'appel pour décider")
    if result["global_score"] <= NEGATIVE_SCORE:
        text = ("Rappeler le client : il est mécontent malgré un motif simple" if text.startswith("Aucune")
                else text + ", en priorité")
    return text


def summary_row(cid: str, r: dict, meta: dict) -> dict:
    m = meta.get(cid, {})
    return {"Appel": cid, "Domaine": m.get("domaine", "importé"), "Scénario": m.get("scénario", "—"),
            "Sentiment": mood(r["global_score"])[0], "Score": round(r["global_score"], 2),
            "Motif": r.get("main_intent") or "—", "Répliques": len(r["turns"]),
            "À vérifier": sum(confidence(t) < CONFIDENCE_THRESHOLD for t in r["turns"]),
            "Priorité": "à traiter" if r["global_score"] <= NEGATIVE_SCORE else "—"}


# ============================== Éléments d'interface ==============================

def tag(text: str, color: str = MUTED) -> str:
    return (f'<span class="vm-tag" style="color:{color};border-color:{color}55;background:{color}14">'
            f'{html.escape(text)}</span>')


def dot(color: str) -> str:
    return f'<span class="vm-dot" style="background:{color}"></span>'


def sentiment_tag(label: str) -> str:
    """Sentiment : toujours une couleur ET un libellé."""
    return tag(label, {"Mécontent": NEG, "Satisfait": POS, "Neutre": NEU}.get(label, MUTED))


def wave(n: int = 28, height: int = 30, seed: int = 3) -> str:
    """Motif de marque : une onde sonore décorative (ce ne sont pas des données)."""
    heights = (np.abs(np.sin(np.linspace(0, 3 * np.pi, n) + seed)) * 0.75 + 0.25) * height
    return '<div class="vm-wave-deco">' + "".join(f'<i style="height:{h:.0f}px"></i>' for h in heights) + "</div>"


def kpi(label: str, value: str, sub: str, delay: float) -> str:
    return (f'<div class="vm-card vm-in" style="animation-delay:{delay:.2f}s"><div class="vm-eyebrow">{label}</div>'
            f'<div class="vm-kpi">{value}</div><div class="vm-sub">{sub}</div></div>')


def header(title: str, subtitle: str = "") -> None:
    st.markdown(f'<div class="vm-page"><div class="vm-h1">{html.escape(title)}</div>'
                f'<div class="vm-sub">{subtitle}</div></div>', unsafe_allow_html=True)


def highlight(turn: dict) -> str:
    """Texte d'une réplique avec ses entités surlignées dans la couleur de leur type."""
    out, cursor, text = [], 0, turn["text"]
    for e in sorted(turn["entities"], key=lambda e: e["start"]):
        if e["start"] < cursor:
            continue
        name, color = ENTITY_TYPES.get(e["label"], (e["label"], MUTED))
        out.append(html.escape(text[cursor:e["start"]]))
        out.append(f'<mark style="background:{color}30;border-bottom:1px solid {color}" title="{name}">'
                   f'{html.escape(text[e["start"]:e["end"]])}</mark>')
        cursor = e["end"]
    return "".join(out) + html.escape(text[cursor:])


def bubble(t: dict, k: int) -> str:
    color = POLARITY.get(t["polarity"], MUTED)
    side = "client" if t["speaker"] == "CLIENT" else "agent"
    when = f' · {t["start"]:.0f} s' if t.get("start") is not None else ""
    tags = [tag(t["polarity"], color)]
    if t.get("emotion") and t["emotion"] != "neutre":
        tags.append(tag(t["emotion"], ACCENT))
    if t.get("intent"):
        tags.append(tag(t["intent"], INFO))
    if confidence(t) < CONFIDENCE_THRESHOLD:
        tags.append(tag("à vérifier", GOLD))
    return (f'<div class="vm-row {side} vm-in" style="animation-delay:{0.03 * k:.2f}s"><div class="vm-bubble">'
            f'<div class="vm-who">{dot(color)}{k + 1} · {t["speaker"]}{when}</div>{highlight(t)}'
            f'<div>{"".join(tags)}</div></div></div>')


def plot_layout(fig: go.Figure, height: int) -> go.Figure:
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=8, b=0), plot_bgcolor="rgba(0,0,0,0)",
                      paper_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter, Segoe UI, sans-serif", color=MUTED, size=12),
                      hoverlabel=dict(bgcolor="#1E1E22", bordercolor="#333", font_color=TEXT),
                      legend=dict(orientation="h", y=1.12, x=1, xanchor="right", bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(showgrid=False, zeroline=False)
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.05)", zeroline=False)
    return fig


def mood_axis(fig: go.Figure) -> go.Figure:
    fig.update_yaxes(range=[-1.05, 1.05], tickvals=[-1, 0, 1], ticktext=["négatif", "neutre", "positif"],
                     zeroline=True, zerolinecolor="rgba(255,255,255,0.18)")
    return fig


def mood_chart(turns: list[dict], curve: list[float], height: int = 250) -> go.Figure:
    """Humeur réplique par réplique : au-dessus de 0 = positif, en dessous = négatif."""
    fig = go.Figure(go.Scatter(x=list(range(1, len(curve) + 1)), y=curve, mode="lines", hoverinfo="skip",
                               line=dict(color=ACCENT, width=2.5, shape="spline"), fill="tozeroy",
                               fillcolor="rgba(244,114,48,0.12)", showlegend=False))
    for speaker, name, color in [("AGENT", "Agent", INFO), ("CLIENT", "Client", ACCENT)]:
        idx = [i for i, t in enumerate(turns) if t["speaker"] == speaker]
        fig.add_trace(go.Scatter(x=[i + 1 for i in idx], y=[curve[i] for i in idx], mode="markers", name=name,
                                 marker=dict(size=9, color=color, line=dict(color="#111113", width=2)),
                                 text=[html.escape(turns[i]["text"][:90]) for i in idx],
                                 hovertemplate="<b>Réplique %{x}</b><br>%{text}<br>humeur %{y:+.2f}<extra></extra>"))
    plot_layout(fig, height).update_xaxes(dtick=1)
    return mood_axis(fig)


def open_call(cid: str) -> None:
    """Rappel de bouton : ouvre le détail d'un appel (s'exécute avant le script, peut donc changer le menu)."""
    st.session_state["page"] = "Détail d'un appel"
    st.session_state["current_call"] = cid


def ask_about(cid: str) -> None:
    st.session_state["page"] = "Assistant"
    st.session_state["assistant_scope"] = cid


# ============================== Questions-réponses ==============================

def ask(question: str, cid: str, turns: list[dict]) -> dict:
    """Réponse extractive + réplique d'où elle vient ; `found` est faux si le modèle est trop peu sûr."""
    ns = get_pipeline()
    context = ns["format_conversation"](turns)            # une ligne par réplique : « Agent : … »
    pred = ns["answer"](question, context)
    line = min(context[:pred["start"]].count("\n"), len(turns) - 1)
    start_in_line = pred["start"] - (context.rfind("\n", 0, pred["start"]) + 1)
    offset = start_in_line - (context.split("\n")[line].find(" : ") + 3)
    return {"question": question, "call": cid, "answer": pred["answer"], "score": pred["score"], "line": line,
            "offset": offset, "found": pred["score"] >= ANSWER_THRESHOLD}


def answer_block(item: dict, turns: list[dict], k: int) -> None:
    st.markdown(f'<div class="vm-q vm-in">{html.escape(item["question"])}</div>', unsafe_allow_html=True)
    if not item["found"]:
        where = "les appels analysés" if item.get("scope_all") else f"l'appel {item['call']}"
        st.markdown(f'<div class="vm-a" style="border-color:{MUTED}">Je ne trouve pas cette information dans '
                    f'{html.escape(where)}.<div class="vm-sub">meilleur score {item["score"]:.1f}, sous le seuil de '
                    f'{ANSWER_THRESHOLD:.0f}</div></div>', unsafe_allow_html=True)
        return
    turn = turns[item["line"]]
    text, a, i = turn["text"], item["answer"], item["offset"]
    if text[i:i + len(a)] != a:
        i = text.find(a)
    source = (html.escape(text[:i]) + f'<mark style="background:{ACCENT}33;border-bottom:1px solid {ACCENT}">'
              f'{html.escape(a)}</mark>' + html.escape(text[i + len(a):])) if i >= 0 else html.escape(text)
    who = "le client" if turn["speaker"] == "CLIENT" else "l'agent"
    st.markdown(f'<div class="vm-a"><span style="font-size:1.05rem;color:{TEXT}">{html.escape(a)}</span>'
                f'<div class="vm-sub" style="margin-top:.35rem">dit par {who} · appel {item["call"]} · réplique '
                f'{item["line"] + 1} · score {item["score"]:.1f}</div><div class="vm-source">« {source} »</div></div>',
                unsafe_allow_html=True)
    st.button(f"Ouvrir la conversation source · {item['call']}", key=f"src-{k}", on_click=open_call, args=(item["call"],))


# ============================== État, barre latérale, barre du haut ==============================

results = load_results()
meta = call_metadata()
rows = [summary_row(cid, r, meta) for cid, r in results.items()]
to_treat = sorted((r for r in rows if r["Priorité"] == "à traiter"), key=lambda r: r["Score"])
st.session_state.setdefault("page", PAGES[0])
if results and st.session_state.get("current_call") not in results:
    st.session_state["current_call"] = to_treat[0]["Appel"] if to_treat else next(iter(results))

BADGES = {"Vue d'ensemble": len(to_treat), "Conversations": len(results)}
with st.sidebar:
    st.markdown('<div class="vm-brand"><div class="vm-logo">'
                + "".join(f'<i style="height:{h}px;animation-delay:{d}s"></i>'
                          for h, d in [(10, 0), (18, .2), (24, .4), (14, .1), (20, .3)])
                + '</div><div><div style="font-family:var(--vm-serif);font-size:1.15rem;font-weight:600">VoiceMind AI</div>'
                  '<div class="vm-sub">Analyse des appels</div></div></div>', unsafe_allow_html=True)
    query = st.text_input("Rechercher", placeholder="Rechercher un appel, un mot…", label_visibility="collapsed")
    st.markdown('<div class="vm-eyebrow" style="margin:.8rem 0 .3rem">Menu</div>', unsafe_allow_html=True)
    st.radio("Menu", PAGES, key="page", label_visibility="collapsed",
             format_func=lambda p: f"{p} · {BADGES[p]}" if BADGES.get(p) else p)
    st.markdown('<div class="vm-profile"><div class="vm-avatar">SV</div><div><div style="font-size:.85rem">Superviseur'
                '</div><div class="vm-sub">session de démonstration</div></div></div>', unsafe_allow_html=True)

page = st.session_state["page"]
if query:                                   # une recherche affiche la liste des conversations filtrée
    page = "Conversations"
if not results and page not in ("Importer un audio", "Modèles"):
    page = "Importer un audio"

crumbs = ["VoiceMind", page] + ([st.session_state["current_call"]] if page == "Détail d'un appel" else [])
trail = " / ".join(f"<b>{html.escape(c)}</b>" if i == len(crumbs) - 1 else html.escape(c) for i, c in enumerate(crumbs))
top_left, top_right = st.columns([3, 2], vertical_alignment="center")
top_left.markdown(f'<div class="vm-crumb">{trail}</div>', unsafe_allow_html=True)
top_right.markdown(f'<div style="display:flex;gap:.5rem;justify-content:flex-end;flex-wrap:wrap">'
                   f'<span class="vm-badge">{dot(ACCENT)}Appels synthétiques · analyse réelle</span>'
                   f'<span class="vm-badge" title="clients mécontents">Alertes <span class="vm-pill">{len(to_treat)}'
                   f'</span></span></div>', unsafe_allow_html=True)


# ============================== Pages ==============================

def page_overview() -> None:
    header("Vue d'ensemble", f"{len(results)} appels analysés par le pipeline · un appel est « à traiter » quand le "
                             f"score du client est inférieur ou égal à {NEGATIVE_SCORE:+.1f}")
    st.write("")
    durations = [d for d in (duration(r) for r in results.values()) if d]
    negative = sum(r["Sentiment"] == "Mécontent" for r in rows)
    cards = [("Appels analysés", str(len(results)), f"{sum(r['Répliques'] for r in rows)} répliques au total"),
             ("Durée moyenne", f"{np.mean(durations) / 60:.1f} min" if durations else "—",
              f"sur {len(durations)} appel(s) audio" if durations else "non mesurée : appels sans audio"),
             ("Appels négatifs", f"{100 * negative / len(rows):.0f} %", f"{negative} client(s) mécontent(s)"),
             ("À traiter", str(len(to_treat)), "du plus urgent au moins urgent")]
    for k, (col, card) in enumerate(zip(st.columns(4), cards)):
        col.markdown(kpi(*card, delay=0.05 * k), unsafe_allow_html=True)
    st.write("")

    left, right = st.columns([2, 1], gap="medium")
    with left, st.container(key="card-a"):
        st.markdown('<div class="vm-h2">Sentiment au fil des appels</div><div class="vm-sub">Humeur moyenne du client '
                    'selon le moment de l\'appel, du début à la fin, sur tous les appels analysés.</div>',
                    unsafe_allow_html=True)
        sums, counts = np.zeros(10), np.zeros(10)
        for r in results.values():
            last = max(len(r["turns"]) - 1, 1)
            for i, (t, v) in enumerate(zip(r["turns"], r["sentiment_curve"])):
                if t["speaker"] == "CLIENT":
                    b = min(int(i / last * 10), 9)
                    sums[b] += v
                    counts[b] += 1
        mean = [s / c if c else None for s, c in zip(sums, counts)]
        x = [f"{10 * b}–{10 * (b + 1)} %" for b in range(10)]
        fig = go.Figure(go.Scatter(x=x, y=mean, mode="lines+markers", connectgaps=True,
                                   line=dict(color=ACCENT, width=2.5, shape="spline"), fill="tozeroy",
                                   fillcolor="rgba(244,114,48,0.12)", marker=dict(size=7), customdata=counts,
                                   hovertemplate="%{x} de l'appel<br>humeur moyenne %{y:+.2f}"
                                                 "<br>%{customdata:.0f} répliques<extra></extra>"))
        st.plotly_chart(mood_axis(plot_layout(fig, 260)), width="stretch", config={"displayModeBar": False})
    with right, st.container(key="card-b"):
        satisfied = sum(r["Sentiment"] != "Mécontent" for r in rows)
        st.markdown('<div class="vm-h2">Satisfaction</div><div class="vm-sub">Part des appels où le client n\'est '
                    'pas mécontent.</div>', unsafe_allow_html=True)
        gauge = go.Figure(go.Indicator(mode="gauge+number", value=100 * satisfied / len(rows),
                                       number=dict(suffix=" %", valueformat=".0f", font=dict(color=TEXT, size=34)),
                                       gauge=dict(axis=dict(range=[0, 100], tickcolor=MUTED), bar=dict(color=ACCENT),
                                                  bgcolor="rgba(255,255,255,.04)", borderwidth=0,
                                                  steps=[dict(range=[0, 50], color="rgba(240,86,106,.16)"),
                                                         dict(range=[50, 100], color="rgba(43,196,138,.12)")])))
        st.plotly_chart(plot_layout(gauge, 210), width="stretch", config={"displayModeBar": False})
        shares = Counter(r["Sentiment"] for r in rows)
        st.markdown("".join(f'{sentiment_tag(s)}<span class="vm-sub" style="margin-right:.6rem">{shares.get(s, 0)}</span>'
                            for s in ["Satisfait", "Neutre", "Mécontent"]), unsafe_allow_html=True)

    st.write("")
    left, right = st.columns([1, 1], gap="medium")
    with left, st.container(key="card-c"):
        st.markdown('<div class="vm-h2">Principaux motifs d\'appel</div><div class="vm-sub">Motif le plus fréquent dans '
                    'les répliques du client, par appel.</div>', unsafe_allow_html=True)
        motifs = Counter(r["Motif"] for r in rows).most_common(6)[::-1]
        fig = go.Figure(go.Bar(x=[n for _, n in motifs], y=[m for m, _ in motifs], orientation="h",
                               marker=dict(color=ACCENT, cornerradius=6),
                               hovertemplate="%{y} : %{x} appel(s)<extra></extra>"))
        st.plotly_chart(plot_layout(fig, 250).update_xaxes(dtick=1), width="stretch", config={"displayModeBar": False})
    with right, st.container(key="card-d"):
        st.markdown(f'<div class="vm-h2">Alertes prioritaires</div><div class="vm-sub">{len(to_treat)} appel(s) à '
                    f'traiter, le plus négatif en premier.</div>', unsafe_allow_html=True)
        if not to_treat:
            st.markdown('<div class="vm-sub" style="margin-top:.8rem">Aucune alerte.</div>', unsafe_allow_html=True)
        for r in to_treat[:5]:
            info, go_col = st.columns([4, 1], vertical_alignment="center")
            info.markdown(f'<div class="vm-item"><div class="vm-bar" style="background:{NEG}"></div>'
                          f'<div style="min-width:0"><b>{r["Appel"]}</b> {sentiment_tag("Mécontent")}'
                          f'<span class="vm-sub">{html.escape(r["Domaine"])} · {html.escape(r["Motif"])}</span>'
                          f'<div class="vm-sub vm-ellipsis">{html.escape(r["Scénario"])} · score {r["Score"]:+.2f}'
                          f'</div></div></div>', unsafe_allow_html=True)
            go_col.button("Ouvrir", key=f"alert-{r['Appel']}", on_click=open_call, args=(r["Appel"],), width="stretch")


def page_conversations() -> None:
    header("Conversations", "Tous les appels analysés : recherchez (barre latérale), filtrez, triez, exportez, puis "
                            "ouvrez un appel.")
    st.write("")
    with st.container(key="card-a"):
        f1, f2, f3, f4 = st.columns(4)
        sentiments = f1.multiselect("Sentiment", ["Mécontent", "Neutre", "Satisfait"], placeholder="Tous")
        motifs = f2.multiselect("Motif", sorted({r["Motif"] for r in rows}), placeholder="Tous")
        domains = f3.multiselect("Domaine", sorted({r["Domaine"] for r in rows}), placeholder="Tous")
        order = f4.selectbox("Trier par", ["Score (plus négatif d'abord)", "Appel", "Répliques", "À vérifier"])
        text = (query or "").lower().strip()
        shown = [r for r in rows
                 if (not sentiments or r["Sentiment"] in sentiments) and (not motifs or r["Motif"] in motifs)
                 and (not domains or r["Domaine"] in domains)
                 and (not text or text in r["Appel"].lower() or text in r["Scénario"].lower()
                      or any(text in t["text"].lower() for t in results[r["Appel"]]["turns"]))]
        shown.sort(key={"Appel": lambda r: r["Appel"], "Répliques": lambda r: -r["Répliques"],
                        "À vérifier": lambda r: -r["À vérifier"]}.get(order, lambda r: r["Score"]))
        st.markdown(f'<div class="vm-sub" style="margin:.3rem 0 .5rem">{len(shown)} appel(s) sur {len(rows)}'
                    + (f' · recherche « {html.escape(query)} »' if query else "")
                    + " · cliquez sur une ligne pour la sélectionner</div>", unsafe_allow_html=True)
        event = st.dataframe(shown, hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                             key="table", column_config={
                                 "Score": st.column_config.ProgressColumn("Score", min_value=-1, max_value=1,
                                                                          format="%+.2f")})
        picked = event.selection.rows if event else []
        b1, b2, _ = st.columns([1.3, 1.3, 3])
        if picked and picked[0] < len(shown):
            b1.button(f"Ouvrir {shown[picked[0]]['Appel']}", type="primary", width="stretch",
                      on_click=open_call, args=(shown[picked[0]]["Appel"],))
        lines = [list(shown[0])] + [list(r.values()) for r in shown] if shown else [["aucun appel"]]
        b2.download_button("Exporter en CSV", "\ufeff" + "\n".join(";".join(map(str, line)) for line in lines),
                           file_name="voicemind_conversations.csv", mime="text/csv", width="stretch")


def waveform(path: Path) -> go.Figure:
    """Onde sonore réelle du fichier : enveloppe (maximum absolu) sur 160 tranches."""
    data, rate = sf.read(str(path), always_2d=True)
    mono = np.abs(data).max(axis=1)
    env = np.array([c.max() if len(c) else 0 for c in np.array_split(mono, 160)])
    x = np.linspace(0, len(mono) / rate, len(env))
    fig = go.Figure([go.Bar(x=x, y=env, marker=dict(color=ACCENT), hovertemplate="%{x:.0f} s<extra></extra>"),
                     go.Bar(x=x, y=-env, marker=dict(color=ACCENT), hoverinfo="skip")])
    plot_layout(fig, 110).update_layout(barmode="overlay", showlegend=False, bargap=0.35)
    fig.update_yaxes(visible=False)
    fig.update_xaxes(ticksuffix=" s")
    return fig


def page_detail() -> None:
    ids = list(results)
    cid = st.session_state["current_call"]
    r = results[cid]
    turns, curve = r["turns"], r["sentiment_curve"]
    m = meta.get(cid, {})
    label, color = mood(r["global_score"])
    head, pick = st.columns([3, 1.2], vertical_alignment="bottom")
    with head:
        header(f"Appel {cid}", f'{html.escape(m.get("domaine", "appel importé"))} · '
                               f'{html.escape(m.get("scénario", "—"))} · {len(turns)} répliques')
    choice = pick.selectbox("Appel", ids, index=ids.index(cid), label_visibility="collapsed",
                            format_func=lambda c: f"{c} — {results[c].get('main_intent') or '?'}")
    if choice != cid:
        st.session_state["current_call"] = choice
        st.rerun()

    with st.container(key="card-a"):
        audio = AUDIO / f"{cid}.wav"
        if audio.exists():
            st.markdown('<div class="vm-eyebrow">Enregistrement</div>', unsafe_allow_html=True)
            st.plotly_chart(waveform(audio), width="stretch", config={"displayModeBar": False})
            st.audio(str(audio))
        else:
            st.markdown(f'<div style="display:flex;align-items:center;gap:1rem">{wave(40)}<div class="vm-sub">Pas '
                        f'd\'enregistrement pour cet appel : l\'analyse porte sur la transcription seule. Importez un '
                        f'audio pour voir son onde sonore et les horodatages.</div></div>', unsafe_allow_html=True)
    st.write("")

    left, right = st.columns([1.7, 1], gap="medium")
    with left, st.container(key="card-b"):
        st.markdown('<div class="vm-h2">Transcription</div><div class="vm-sub">Agent à gauche, client à droite ; '
                    'sentiment de chaque passage, horodatage quand l\'appel vient d\'un audio.</div>',
                    unsafe_allow_html=True)
        st.markdown("".join(bubble(t, k) for k, t in enumerate(turns)), unsafe_allow_html=True)
    with right:
        with st.container(key="card-c"):
            conf = [t["confidence"] for t in turns if t.get("intent") == r["main_intent"] and "confidence" in t]
            st.markdown(f'<div class="vm-eyebrow">Sentiment du client</div><div class="vm-kpi" style="color:{color}">'
                        f'{label}</div><div class="vm-sub">score {r["global_score"]:+.2f} sur une échelle de −1 à +1, '
                        f'la fin de l\'appel compte davantage</div>'
                        f'<div class="vm-eyebrow" style="margin-top:1rem">Intention</div><div class="vm-h2">'
                        f'{html.escape(r["main_intent"] or "non détectée")}</div>'
                        + (tag(f"confiance {max(conf):.0%}", INFO) if conf else "")
                        + f'<div class="vm-eyebrow" style="margin-top:1rem">Action recommandée</div>'
                          f'<div style="color:{TEXT};margin-top:.2rem">{html.escape(action(r))}</div>'
                          f'<div class="vm-sub">règle simple selon le motif et le sentiment</div>',
                        unsafe_allow_html=True)
            st.plotly_chart(mood_chart(turns, curve, 170), width="stretch", config={"displayModeBar": False})
        st.write("")
        with st.container(key="card-d"):
            groups = defaultdict(list)
            for t in turns:
                for e in t["entities"]:
                    groups[e["label"]].append(e["text"])
            infos = "".join(f'<div style="margin-top:.45rem">{dot(ENTITY_TYPES.get(k, (k, MUTED))[1])}'
                            f'<span class="vm-sub">{ENTITY_TYPES.get(k, (k,))[0]}</span> '
                            f'{html.escape(", ".join(dict.fromkeys(v)))}</div>' for k, v in sorted(groups.items()))
            st.markdown(f'<div class="vm-eyebrow">Résumé</div><div class="vm-summary" style="margin-top:.5rem">'
                        f'{html.escape(r["summary"])}</div><div class="vm-eyebrow" style="margin-top:1rem">'
                        f'Informations clés</div>{infos or "<div class=vm-sub>Aucune.</div>"}', unsafe_allow_html=True)
            for w in r["warnings"]:
                st.caption(w)
            st.write("")
            st.button("Poser une question sur cet appel", width="stretch", on_click=ask_about, args=(cid,))


def page_import() -> None:
    header("Importer un audio", "L'analyse est réelle : le fichier passe par tout le pipeline (quelques minutes sur "
                                "CPU). Les étapes s'affichent au moment où le pipeline les exécute.")
    st.write("")
    with st.container(key="card-a"):
        upload = st.file_uploader("Glissez-déposez un enregistrement (wav ou flac ; stéréo de préférence, un canal "
                                  "par interlocuteur)", type=["wav", "flac"])
        steps = ["Transcription", "Langue", "Sentiment", "Intention", "Extraction", "Résumé"]
        st.markdown('<div class="vm-flow" style="margin-top:.6rem">' + '<span class="vm-arrow">›</span>'.join(
            f'<div class="vm-step vm-in" style="animation-delay:{0.06 * k:.2f}s">{s}</div>'
            for k, s in enumerate(steps)) + "</div>", unsafe_allow_html=True)
        if upload and st.button("Lancer l'analyse", type="primary"):
            ns = get_pipeline()
            with st.status("Analyse en cours…", expanded=True) as status:
                # On suit les vraies étapes : analyze_call appelle ces fonctions, on les enveloppe le temps de l'analyse
                labels = {"transcribe_call": "Transcription (Whisper) et séparation agent / client",
                          "predict_sentiment": "Sentiment et émotion de chaque réplique",
                          "predict_intent": "Intention des répliques du client",
                          "extract_entities": "Extraction des informations clés",
                          "summarize_call": "Résumé de l'appel"}
                originals, seen = {name: ns[name] for name in labels}, set()

                def traced(name):
                    def run(*args, **kwargs):
                        if name not in seen:
                            seen.add(name)
                            status.write(f"{labels[name]}…")
                            if name == "predict_sentiment":
                                status.write(f"Langue : {ns['cfg_asr']['language']} (fixée dans configs/asr.yaml, "
                                             f"pas de détection automatique)")
                        return originals[name](*args, **kwargs)
                    return run

                ns.update({name: traced(name) for name in labels})
                try:
                    with tempfile.TemporaryDirectory() as folder:
                        tmp = Path(folder) / f"appel{Path(upload.name).suffix}"
                        tmp.write_bytes(upload.getvalue())
                        new = analyze_file(ns, tmp, call_id=Path(upload.name).stem)
                finally:
                    ns.update(originals)
                ns["save_result"](new)
                status.update(label=f"Analyse terminée : {new['call_id']}", state="complete")
            st.button(f"Ouvrir {new['call_id']}", type="primary", on_click=open_call, args=(new["call_id"],))


def page_assistant() -> None:
    header("Assistant", "Questions sur les appels. Le modèle recopie le passage qui répond le mieux et donne sa source ; "
                        "s'il n'est pas assez sûr, il le dit.")
    st.write("")
    with st.container(key="card-a"):
        options = ["Tous les appels"] + list(results)
        scope = st.session_state.get("assistant_scope", "Tous les appels")
        scope = st.selectbox("Rechercher dans", options, index=options.index(scope) if scope in options else 0)
        st.session_state["assistant_scope"] = scope
        history = st.session_state.setdefault("assistant_history", [])
        picked = None
        for col, suggestion in zip(st.columns(len(SUGGESTIONS)), SUGGESTIONS):
            if col.button(suggestion, width="stretch"):
                picked = suggestion
        with st.form("ask", clear_on_submit=True, border=False):
            q_col, s_col = st.columns([5, 1], vertical_alignment="bottom")
            typed = q_col.text_input("Votre question", placeholder="Combien le client sera-t-il remboursé ?")
            sent = s_col.form_submit_button("Demander", type="primary", width="stretch")
        question = picked or (typed if sent and typed.strip() else None)
        if question:
            with st.spinner("Recherche dans les appels…"):
                targets = list(results) if scope == "Tous les appels" else [scope]
                best = max((ask(question, c, results[c]["turns"]) for c in targets), key=lambda a: a["score"])
                best["scope_all"] = scope == "Tous les appels"
                history.append(best)
        for k, item in enumerate(reversed(history)):
            if item["call"] in results:
                answer_block(item, results[item["call"]]["turns"], k)


def training_curves() -> go.Figure | None:
    """Courbes réelles d'entraînement (F1 macro de validation par époque), lues dans trainer_state.json."""
    fig, found = go.Figure(), False
    for name, label, color in [("polarity", "polarité", ACCENT), ("emotion", "émotion", INFO)]:
        states = sorted((RUNS / "sentiment" / name).glob("checkpoint-*/trainer_state.json"),
                        key=lambda p: int(p.parent.name.split("-")[1]))
        if not states:
            continue
        log = [e for e in json.loads(states[-1].read_text(encoding="utf-8"))["log_history"] if "eval_f1_macro" in e]
        fig.add_trace(go.Scatter(x=[e["epoch"] for e in log], y=[e["eval_f1_macro"] for e in log], mode="lines+markers",
                                 name=label, line=dict(color=color, width=2.5)))
        found = True
    if not found:
        return None
    plot_layout(fig, 240).update_xaxes(title="époque", dtick=1)
    fig.update_yaxes(title="F1 macro (validation)", range=[0, 1])
    return fig


def page_models() -> None:
    header("Modèles", "Le pipeline, les modèles utilisés et leurs scores, tels que mesurés dans les notebooks "
                      "d'évaluation.")
    st.write("")
    with st.container(key="card-a"):
        st.markdown('<div class="vm-h2">Pipeline NLP</div>', unsafe_allow_html=True)
        flow = [("Audio", "wav / flac"), ("Whisper", "transcription"), ("Séparation", "agent / client"),
                ("CamemBERT", "sentiment, émotion"), ("CamemBERT", "intention"), ("CamemBERT-NER", "informations clés"),
                ("BARThez", "résumé"), ("CamemBERT-QA", "assistant"), ("JSON", "tableau de bord")]
        st.markdown('<div class="vm-flow" style="margin-top:.5rem">' + '<span class="vm-arrow">→</span>'.join(
            f'<div class="vm-step vm-in" style="animation-delay:{0.05 * k:.2f}s">{a}<small>{b}</small></div>'
            for k, (a, b) in enumerate(flow)) + "</div>", unsafe_allow_html=True)
    st.write("")
    left, right = st.columns([1, 1], gap="medium")
    with left, st.container(key="card-b"):
        st.markdown('<div class="vm-h2">Architecture : CamemBERT</div><div class="vm-sub">Encodeur Transformer '
                    'pré-entraîné sur du français, que nous avons fine-tuné sur nos appels.</div>'
                    f'<div style="line-height:2;margin-top:.6rem">{dot(ACCENT)}12 couches d\'encodeur, 12 têtes '
                    f'd\'attention<br>{dot(ACCENT)}vecteurs de 768 dimensions, 110 M de paramètres<br>{dot(ACCENT)}'
                    f'32 005 sous-mots (SentencePiece)<br>{dot(ACCENT)}entrée : réplique + réplique précédente (paire '
                    f'de phrases)<br>{dot(ACCENT)}sortie : jeton &lt;s&gt; → couche de classification (3, 5 ou 9 '
                    f'classes)</div>', unsafe_allow_html=True)
    with right, st.container(key="card-c"):
        st.markdown('<div class="vm-h2">Courbes d\'entraînement</div><div class="vm-sub">F1 macro sur la validation à '
                    'chaque époque (journaux de l\'entraînement).</div>', unsafe_allow_html=True)
        fig = training_curves()
        if fig:
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        else:
            st.markdown('<div class="vm-sub">Journaux d\'entraînement absents sur cette machine (checkpoints/runs).'
                        '</div>', unsafe_allow_html=True)
    st.write("")
    with st.container(key="card-d"):
        st.markdown('<div class="vm-h2">Scores mesurés</div><div class="vm-sub">F1 macro et intervalle de confiance à '
                    '95 % (bootstrap par appel, 06_1). Test synthétique : 16 appels ; Accueil UBS : 38 vrais appels, '
                    'annotés par Claude (IA).</div>', unsafe_allow_html=True)
        if TABLE_06_1.exists():
            with open(TABLE_06_1, encoding="utf-8") as f:
                st.dataframe(list(csv.DictReader(f)), hide_index=True, width="stretch")
        st.markdown(f'<div style="line-height:2;margin-top:.6rem">'
                    f'{dot(INFO)}<b>Entités</b> (03_3) : F1 0,70 → 0,89 après fine-tuning<br>'
                    f'{dot(INFO)}<b>Résumé</b> (04_1) : ROUGE-1 0,26 → 0,53 après fine-tuning de BARThez<br>'
                    f'{dot(INFO)}<b>Assistant</b> (04_2) : Exact Match 0,70, F1 0,88 sur 320 questions<br>'
                    f'{dot(INFO)}<b>Transcription</b> (02_3) : WER de Whisper mesuré dans 02_3, à reporter ici</div>',
                    unsafe_allow_html=True)


# Chaque page dans son propre bloc : en changeant de page, Streamlit remplace tout le bloc d'un coup
# (sinon l'ancienne page reste visible en transparence pendant le calcul de la nouvelle)
with st.container(key=f"page-{PAGES.index(page)}"):
    {"Vue d'ensemble": page_overview, "Conversations": page_conversations, "Détail d'un appel": page_detail,
     "Importer un audio": page_import, "Assistant": page_assistant, "Modèles": page_models}[page]()

# --- Préchargement des modèles, une fois la page affichée : la première question répond alors tout de suite ---
if results and "qa_ready" not in st.session_state:
    with st.spinner("Préparation de l'assistant (une seule fois, environ 1 minute)…"):
        get_pipeline()["answer"]("Quelle est l'entreprise ?", "Agent : bonjour.")
    st.session_state["qa_ready"] = True
