# 🎙️ VoiceMind AI

**Analyse intelligente des conversations de centres d'appels, à partir de Transformers pré-entraînés adaptés au français et au domaine du service client.**

> Projet du module **Traitement Automatique du Langage Naturel (NLP)** — HESTIM, cycle ingénieur.
> Équipe : Ivan Junior · Stevy · Traoré — Langue de travail : français — PyTorch + Hugging Face `transformers`.

---

## Sommaire
1. [Contexte et problématique](#1-contexte-et-problématique)
2. [Objectifs](#2-objectifs)
3. [Choix technique : des modèles pré-entraînés](#3-choix-technique--des-modèles-pré-entraînés)
4. [Vue d'ensemble du système](#4-vue-densemble-du-système)
5. [Modèles utilisés](#5-modèles-utilisés)
6. [Tâches NLP](#6-tâches-nlp)
7. [Ce que l'on entraîne](#7-ce-que-lon-entraîne)
8. [Données](#8-données)
9. [Organisation du dépôt](#9-organisation-du-dépôt)
10. [Les notebooks en détail](#10-les-notebooks-en-détail)
11. [Installation et démarrage](#11-installation-et-démarrage)
12. [Configuration](#12-configuration)
13. [Tests et qualité](#13-tests-et-qualité)
14. [Évaluation et métriques](#14-évaluation-et-métriques)
15. [Expériences prévues](#15-expériences-prévues)
16. [Démonstration (API et tableau de bord)](#16-démonstration-api-et-tableau-de-bord)
17. [Méthode de travail en équipe](#17-méthode-de-travail-en-équipe)
18. [Feuille de route](#18-feuille-de-route)
19. [Équipe](#19-équipe)
20. [Références](#20-références)

---

## 1. Contexte et problématique

Un centre d'appels traite chaque jour des milliers de conversations entre clients et agents. Ces échanges
contiennent des informations précieuses : la satisfaction du client, le motif de son appel, les montants et
les dates en jeu, et ce qui a été promis. Ils sont pourtant rarement exploités, parce qu'il faudrait les écouter un par un.

**Problématique :** *à partir de l'enregistrement audio d'un appel, comment produire automatiquement une
analyse structurée (transcription, sentiment, émotion, intention, entités, résumé, réponses à des questions),
et dans quelle mesure des modèles pré-entraînés sur du français générique s'adaptent-ils au domaine des
centres d'appels ?*

## 2. Objectifs

| # | Objectif | Livrable |
|---|---|---|
| O1 | Transcrire l'audio et séparer le client de l'agent | `02_transcription/` |
| O2 | Analyser chaque réplique : sentiment, émotion, intention, entités | `03_comprehension/` |
| O3 | Résumer l'appel et répondre à des questions sur son contenu | `04_generation/` |
| O4 | Construire et annoter un **jeu de données « centre d'appels »** | `01_2_jeu_centre_appels` |
| O5 | **Adapter** (fine-tuning) les modèles à ce domaine et mesurer le gain | `03_1`, `03_2` |
| O6 | Assembler un pipeline **audio → JSON** de bout en bout | `05_1_pipeline` |
| O7 | Justifier chaque choix par des **expériences**, une baseline et une analyse d'erreurs | `06_experiences/` |
| O8 | Présenter le tout dans une **démo** (API + tableau de bord) | `app/`, `07_demo/` |

## 3. Choix technique : des modèles pré-entraînés

Avec l'accord de l'encadrante, le projet s'appuie sur des **Transformers pré-entraînés** disponibles sur
Hugging Face, au lieu de les entraîner de zéro. Entraîner de tels modèles demanderait des centaines
d'heures de GPU ; partir de poids existants (*transfer learning*) est la pratique standard en NLP.

**La contribution de l'équipe porte sur :**
- le **choix** des modèles adaptés au français et à chaque tâche, justifié par des mesures ;
- le **jeu de données « centre d'appels »** annoté, avec un guide d'annotation et l'accord inter-annotateurs ;
- le **fine-tuning** de CamemBERT sur ce domaine (polarité, émotions, intentions) ;
- les **briques ajoutées** : séparation client/agent, détection des montants, courbe et score de sentiment,
  résumé des appels longs (*map-reduce*), Q/R extractif sur une conversation ;
- l'**évaluation rigoureuse** : métriques, baseline TF-IDF, comparaisons zero-shot / fine-tuné, impact des
  erreurs de transcription ;
- l'**interprétabilité** (cartes d'attention) et l'**analyse d'erreurs**.

## 4. Vue d'ensemble du système

```
  Audio de l'appel (.wav)
            │
            ▼
  ┌───────────────────────────┐  02_1  Whisper : audio → segments horodatés
  │      Transcription        │
  └─────────────┬─────────────┘
                ▼
  ┌───────────────────────────┐  02_2  Canaux stéréo / pyannote / alternance
  │ Séparation client / agent │        → répliques [AGENT] / [CLIENT]
  └─────────────┬─────────────┘
                ▼
  ┌──────────────────────────────────────────────────────────────┐
  │                     Analyse par réplique                     │
  │  Sentiment + émotion    Intention          Entités           │
  │  CamemBERT fine-tuné    CamemBERT fine-tuné CamemBERT-NER    │
  │  (03_1)                 (03_2)              + regex montants │
  └─────────────┬────────────────────────────────────────────────┘
                ▼
  ┌──────────────────────────────────────────────────────────────┐
  │                     Analyse de l'appel                       │
  │  Courbe de sentiment · score global · intention principale   │
  │  Résumé (BARThez, 04_0) · Chatbot Q/R (CamemBERT-QA, 04_0)    │
  └─────────────┬────────────────────────────────────────────────┘
                ▼
       Résultat JSON (05_1)  →  API FastAPI · Tableau de bord Streamlit
```

**Exemple de sortie (format visé) :**
```json
{
  "call_id": "c0042",
  "turns": [
    {"speaker": "CLIENT", "start": 3.2, "end": 7.9,
     "text": "Bonjour, ma facture de mars est de 89 euros au lieu de 45.",
     "polarity": "négatif", "emotion": "frustration", "intent": "réclamation",
     "entities": [{"text": "mars", "label": "DATE"}, {"text": "89 euros", "label": "MONTANT"}]},
    {"speaker": "AGENT", "start": 8.1, "end": 10.4,
     "text": "Je vérifie votre dossier tout de suite.",
     "polarity": "neutre", "emotion": "neutre", "entities": []}
  ],
  "main_intent": "réclamation",
  "sentiment_curve": [-0.7, 0.0],
  "global_score": -0.7,
  "summary": "Le client conteste le montant de sa facture de mars ; l'agent vérifie le dossier.",
  "warnings": []
}
```

## 5. Modèles utilisés

| Brique | Modèle (Hugging Face) | Architecture | Paramètres | Utilisation |
|---|---|---|---|---|
| Transcription | `openai/whisper-small` (tiny → medium comparés) | Transformer encodeur-décodeur | 244 M | Tel quel |
| Séparation des locuteurs | `pyannote/speaker-diarization-3.1` *(facultatif)* | Segmentation + embeddings de locuteurs | — | Tel quel |
| Sentiments (référence) | `cmarkea/distilcamembert-base-sentiment` | DistilCamemBERT | 68 M | Zero-shot (1–5 ★ → polarité) |
| Sentiments, émotions, intentions | `almanach/camembert-base` | Encodeur RoBERTa | 110 M | **Fine-tuné par l'équipe** |
| Entités nommées | `Jean-Baptiste/camembert-ner-with-dates` | CamemBERT + tête de tokens | 110 M | Tel quel (+ regex MONTANT) |
| Résumé | `moussaKam/barthez-orangesum-abstract` | Encodeur-décodeur BART | 165 M | Tel quel (fine-tuning facultatif) |
| Questions-réponses | `AgentPublic/camembert-base-squadFR-fquad-piaf` | CamemBERT + tête début/fin | 110 M | Tel quel |

Tous les identifiants sont dans `configs/*.yaml` : changer de modèle ne demande aucune modification du code.

## 6. Tâches NLP

| Tâche | Type | Entrée | Sortie | Notebook |
|---|---|---|---|---|
| Transcription | Parole → texte | audio 16 kHz | segments horodatés | 02_1 |
| Séparation client/agent | Diarisation | audio + segments | répliques AGENT / CLIENT | 02_2 |
| Sentiment | Classification de phrase | réplique (+ réplique précédente) | négatif / neutre / positif | 03_0, 03_1 |
| Émotion | Classification de phrase | réplique (+ contexte) | colère, frustration, satisfaction, inquiétude, neutre | 03_0, 03_1 |
| Intention | Classification de phrase | réplique client | réclamation, résiliation, demande d'information… | 03_0, 03_2 |
| Entités nommées | Étiquetage de tokens | réplique | PER, ORG, LOC, DATE, MONTANT (+ PRODUIT) | 03_0, 03_3 |
| Résumé | Génération (seq2seq) | conversation | 1 à 3 phrases | 04_0, 04_1 |
| Questions-réponses | Extraction de segment | question + conversation | extrait de la conversation | 04_0, 04_2 |

**Au niveau de l'appel :**
- **Courbe de sentiment** : pour chaque réplique, $v_i = P(\text{positif}) - P(\text{négatif})$.
- **Score global** : moyenne des $v_i$ du client, pondérée par $w_i = i$, pour que la fin de l'appel compte davantage.
- **Intention principale** : l'intention la plus fréquente dans les répliques du client.

## 7. Ce que l'on entraîne

| Entraînement | Données | Durée estimée (GPU T4) | Obligatoire ? |
|---|---|---|---|
| Polarité (CamemBERT) | Allociné (facultatif) puis nos appels | ~30 min | ✅ |
| Émotion (CamemBERT) | Nos appels | ~10 min | ✅ |
| Intentions (CamemBERT) | Nos appels (+ MASSIVE, facultatif) | ~15 min | ✅ |
| Entités, ajout de PRODUIT | Nos appels | ~20 min | Facultatif |
| Résumé (BARThez) | Nos appels | ~30 min | Facultatif |

Whisper, pyannote, CamemBERT-NER, BARThez et CamemBERT-QA s'utilisent **sans entraînement**. Le pipeline
fonctionne donc dès le premier jour : tant que les modèles fine-tunés n'existent pas, il utilise le modèle de sentiments zero-shot et signale les briques manquantes dans `warnings`.

## 8. Données

| Corpus | Identifiant | Usage |
|---|---|---|
| **Allociné** | `tblard/allocine` | Pré-adaptation de la polarité |
| **MASSIVE (fr-FR)** | `AmazonScience/massive` | Pré-adaptation des intentions (facultatif) |
| **WikiNER (fr)** | `Jean-Baptiste/wikiner_fr` | Évaluation des entités |
| **OrangeSum** | `EdinburghNLP/orange_sum` | Vérification du résumé (ROUGE) |
| **Common Voice (fr)** | `mozilla-foundation/common_voice_17_0` | Évaluation de Whisper (WER) — accès à accepter |
| **Appels synthétiques** *(générés avec une IA, relus par l'équipe)* | `data/call_center/calls.jsonl` | Fine-tuning |
| **Accueil UBS** *(vrais appels, CC BY-SA, annotés par l'équipe)* | `data/call_center/accueil_ubs.jsonl` | **Évaluation finale** |

Le **jeu « centre d'appels »** (`01_2`) suit le protocole **« entraîner sur du synthétique, tester sur du réel »** :
160 appels synthétiques en 8 domaines (dont un lot de cas difficiles : ironie, double négation, politesse et colère),
pré-annotés puis relus par l'équipe, servent à l'entraînement ; les 38 vrais appels d'Accueil UBS, annotés
par **Claude (IA)** à la demande de l'équipe (κ de Cohen avec un humain sur une partie, si possible), servent au test final.
⚠️ Les données d'entraînement et les étiquettes du test viennent de la même IA : le test UBS évalue la robustesse sur de **vrais textes oraux**,
mais pas l'accord avec des annotateurs humains. Le découpage train/val se fait **par appel**,
pour éviter les fuites de données.

📁 Les données ne sont pas versionnées, **sauf `data/call_center/`** (texte léger, relu en pull request) : `data/` en local, `/content/drive/MyDrive/VoiceMind/data` sur Colab.

## 9. Organisation du dépôt

```
voicemind-ai/
├── notebooks/                    ← tout le code du projet (voir §10)
│   ├── 00_setup/                 environnement, Colab, tests globaux
│   ├── 01_donnees/               corpus publics, jeu centre d'appels, chargement
│   ├── 02_transcription/         Whisper, séparation client/agent, WER
│   ├── 03_comprehension/         sentiments, émotions, intentions, entités, baseline
│   ├── 04_generation/            résumé, questions-réponses
│   ├── 05_integration/           pipeline audio → JSON
│   ├── 06_experiences/           comparaisons, interprétabilité, erreurs
│   └── 07_demo/                  démo de soutenance
├── configs/                      identifiants des modèles + hyperparamètres (un YAML par tâche)
├── app/
│   ├── api.py                    API FastAPI (POST /analyze)
│   └── dashboard.py              tableau de bord Streamlit
├── reports/
│   ├── figures/                  figures générées par save_figure()
│   ├── rapport/                  rapport écrit
│   └── soutenance/               diapositives
├── docs/
│   ├── ROADMAP.md                planning jour par jour
│   ├── ISSUES.md                 issues GitHub ↔ notebooks ↔ responsables
│   ├── TACHES.md                 tâches de chacun, jour par jour (cases à cocher)
│   └── CONVENTIONS.md            règles de travail de l'équipe
├── data/          (hors Git, sauf data/call_center/ : appels annotés)
├── checkpoints/   (hors Git)     modèles fine-tunés
├── CLAUDE.md                     cadre du projet
├── requirements.txt
└── README.md
```

## 10. Les notebooks en détail

Il y a deux types de notebooks :

- 📚 **Bibliothèque** : théorie → fonctions → tests unitaires. Ils ne contiennent aucun entraînement et sont
  réutilisés par d'autres via `%run`. Les modèles n'y sont chargés qu'au premier appel, une seule fois par session.
- 🧪 **Expérience** : données → fine-tuning / évaluation → conclusion. On ne les charge **jamais** via `%run`.

| Notebook | Type | Contenu | Dépend de |
|---|:---:|---|---|
| **00_setup** | | | |
| `00_0_demarrage_colab` | ⚙️ | Drive, clonage, installation, jeton Hugging Face, GPU | — |
| `00_1_commun` | 📚 | Chemins, cache des modèles, graine, `load_config`, `cached`, `run_tests` | — |
| `00_2_tests_globaux` | ⚙️ | Exécute tous les notebooks 📚 et affiche le bilan | tous les 📚 |
| **01_donnees** | | | |
| `01_1_exploration_datasets` | 🧪 | Chargement et statistiques des corpus publics | 01_3 |
| `01_2_jeu_centre_appels` | 🧪 | Schéma JSONL, guide d'annotation, κ de Cohen | 01_3 |
| `01_3_chargement_donnees` | 📚 | `load_public_dataset`, `load_calls`, `split_by_call`, `turns_to_examples`, `format_conversation` | 00_1 |
| `01_4_annotation_rapide` | 🧪 | Outil d'annotation d'Accueil UBS au clavier (codes courts, reprise automatique) | 00_1 |
| **02_transcription** | | | |
| `02_1_transcription_whisper` | 📚 | `load_audio` (rééchantillonnage), `transcribe`, `word_error_rate` | 00_1 |
| `02_2_separation_locuteurs` | 📚 | `transcribe_call` : canaux / pyannote / alternance, `merge_into_turns` | 02_1 |
| `02_3_evaluation_asr` | 🧪 | WER et vitesse de Whisper tiny → medium | 02_2 |
| **03_comprehension** | | | |
| `03_0_modeles_comprehension` | 📚 | `finetune_classifier`, `predict_sentiment`, courbe et score, `predict_intent`, `extract_entities` | 01_3 |
| `03_1_sentiments` | 🧪 | Zero-shot, puis fine-tuning de la polarité et de l'émotion | 03_0 |
| `03_2_intentions` | 🧪 | Fine-tuning des intentions | 03_0 |
| `03_3_entites_nommees` | 🧪 | F1 par entité, fine-tuning facultatif (PRODUIT) | 03_0 |
| `03_4_baseline_tfidf` | 🧪 | TF-IDF + régression logistique | 01_3 |
| `03_5_decouverte_camembert` | 🧪 | Sous-mots, mot masqué, embeddings contextuels de CamemBERT | 00_1 |
| **04_generation** | | | |
| `04_0_modeles_generation` | 📚 | `summarize`, `summarize_call` (*map-reduce*), `answer` (Q/R extractif) | 01_3 |
| `04_1_resume` | 🧪 | ROUGE (OrangeSum, nos appels), glouton vs faisceau | 04_0 |
| `04_2_chatbot_qr` | 🧪 | Exact Match / F1, démonstration | 04_0 |
| **05_integration** | | | |
| `05_1_pipeline` | 📚 | `analyze_transcript`, `analyze_call`, `ask`, `save_result` | 02_2, 03_0, 04_0 |
| **06_experiences** | | | |
| `06_1_comparaisons` | 🧪 | Zero-shot vs fine-tuné, contexte, TF-IDF, taille de Whisper, impact de l'ASR | modèles fine-tunés |
| `06_2_interpretabilite_erreurs` | 🧪 | Cartes d'attention de CamemBERT, typologie des erreurs | 03_0 |
| **07_demo** | | | |
| `07_1_demo_soutenance` | 🧪 | Démo de bout en bout | 05_1 |

**Graphe des dépendances (notebooks 📚) :**
```
00_1 ─┬─ 01_3 ─┬─ 03_0 ─┐
      │        └─ 04_0 ─┼─ 05_1
      └─ 02_1 ── 02_2 ──┘
```

**Structure interne de chaque notebook :**
1. En-tête : numéro, titre, type, phase/issue, responsable, relecteur, objectif, dépendances, produits, sommaire.
2. Cellule d'initialisation commune (identique partout, à ne pas modifier).
3. Chargement des dépendances : `%run "{NB}/03_comprehension/03_0_modeles_comprehension.ipynb"`.
4. Sections numérotées : théorie (Markdown + LaTeX + référence), puis le code.
5. **Tests unitaires** (📚) ou **Conclusion** (🧪) : résultats, limites, pistes.

## 11. Installation et démarrage

### Prérequis
- Python ≥ 3.10
- Un GPU pour les fine-tunings et Whisper (un T4 sur Colab suffit) ; le CPU suffit pour les tests rapides
- Un compte Hugging Face avec un jeton en lecture. Il faut aussi accepter les conditions de Common Voice et de pyannote sur leur page Hugging Face, si vous les utilisez.

### En local
```bash
git clone https://github.com/AMij0101982872/NLP-CALL-CENTER.git voicemind-ai
cd voicemind-ai
python -m venv .venv && source .venv/bin/activate     # Windows : .venv\Scripts\activate
pip install -r requirements.txt
nbstripout --install                                   # obligatoire avant le premier commit
jupyter lab
```
Ouvrir ensuite `notebooks/00_setup/00_2_tests_globaux.ipynb` et tout exécuter : chaque ligne doit être ✅.

> 💡 **Windows + Anaconda :** en cas de plantage OpenMP (`libiomp5md.dll`), `00_1_commun` définit déjà
> `KMP_DUPLICATE_LIB_OK=TRUE`. L'audio est lu avec `soundfile` et rééchantillonné avec `scipy` : `ffmpeg` n'est pas nécessaire.

### Sur Google Colab
1. `Exécution → Modifier le type d'exécution → GPU T4`.
2. Ajouter les secrets `GITHUB_TOKEN` et `HF_TOKEN` dans l'onglet 🔑 *Secrets*.
3. Ouvrir et exécuter `notebooks/00_setup/00_0_demarrage_colab.ipynb`.
4. Données, modèles fine-tunés et cache Hugging Face : `/content/drive/MyDrive/VoiceMind/` (les modèles ne sont téléchargés qu'une fois).

### Utiliser le pipeline dans un nouveau notebook
```python
# Cellule d'initialisation commune
from pathlib import Path
ROOT = next(p for p in [Path.cwd(), *Path.cwd().parents, Path("/content/voicemind-ai")]
            if (p / "CLAUDE.md").exists())
%run "{ROOT}/notebooks/00_setup/00_1_commun.ipynb"

# Charger le pipeline (et automatiquement la transcription, la compréhension et la génération)
%run "{NB}/05_integration/05_1_pipeline.ipynb"

result = analyze_call(DATA / "call_center" / "audio" / "c0001.wav")
print(result["summary"], result["global_score"])
print(ask("Quel montant est remboursé ?", result))
```

## 12. Configuration

Les identifiants de modèles et les hyperparamètres sont dans `configs/`, chargés avec `load_config("nom")`.

| Fichier | Contenu |
|---|---|
| `asr.yaml` | Modèle Whisper, langue, découpage en blocs de 30 s ; méthode de séparation client/agent |
| `sentiment.yaml` | Modèle de base, modèle zero-shot, dossiers des modèles fine-tunés, contexte, hyperparamètres |
| `intent.yaml` | Modèle de base, dossier du modèle fine-tuné, hyperparamètres |
| `ner.yaml` | Modèle NER, seuil de confiance, modèle fine-tuné facultatif |
| `summary.yaml` | Modèle de résumé, longueur maximale, taille du faisceau, pénalité de longueur |
| `qa.yaml` | Modèle Q/R, taille de fenêtre, chevauchement (`stride`), longueur maximale de réponse |

## 13. Tests et qualité

- Chaque notebook 📚 se termine par une section **Tests unitaires** : des fonctions `test_*` exécutées par
  `run_tests(...)`, qui affiche ✅ (réussi), ❌ (échec) ou ⏭ (ignoré).
- **Tests rapides** (toujours exécutés, sans modèle) :
  - logique pure : rééchantillonnage audio, WER, regroupement des segments en répliques ;
  - attribution des locuteurs par chevauchement ou par alternance ;
  - correspondance étoiles → polarité, courbe et score global ;
  - détection des montants, découpage des appels longs ;
  - découpage par appel, mise en forme des exemples avec contexte.
- **Tests lents** (`requires_models()`, activés avec `VOICEMIND_SLOW_TESTS=1`) : ils exécutent les vrais
  modèles sur un appel d'exemple (sentiment de la dernière réplique, entités DATE et MONTANT, résumé,
  réponse extractive « 44 euros »).
- `00_2_tests_globaux` exécute tous les notebooks 📚 (avec `nbclient`, sans les modifier) et produit un tableau de
  bilan. **À lancer avant chaque pull request.**

## 14. Évaluation et métriques

| Tâche | Métriques |
|---|---|
| Transcription | **WER** = (S + D + I) / N, sur texte normalisé ; temps de traitement |
| Sentiments, émotions, intentions | Accuracy, **F1 macro**, matrice de confusion, rapport par classe |
| Entités nommées | Précision, rappel, F1 au niveau des entités (bornes et type exacts) |
| Résumé | ROUGE-1, ROUGE-2, ROUGE-L |
| Questions-réponses | Exact Match, F1 sur les mots |
| Annotation | κ de Cohen entre annotateurs |

Protocole commun : mêmes découpages pour tous les modèles. On évalue sur le jeu de test **une seule fois**, à la fin.

## 15. Expériences prévues

| Question | Comparaison | Notebook |
|---|---|---|
| Le fine-tuning sur notre domaine aide-t-il ? | zero-shot (DistilCamemBERT ★) / CamemBERT fine-tuné | 03_1, 06_1 |
| Le contexte conversationnel aide-t-il ? | avec / sans réplique précédente | 06_1 |
| Un Transformer apporte-t-il plus qu'un modèle classique ? | TF-IDF + régression logistique / CamemBERT | 03_4, 06_1 |
| Quelle taille de Whisper choisir ? | tiny / base / small / medium : WER et temps | 02_3 |
| Quel est l'impact des erreurs de transcription ? | analyses sur transcription de référence / transcription Whisper | 06_1 |
| Le faisceau améliore-t-il le résumé ? | `num_beams` ∈ {1, 2, 4, 8} : ROUGE et temps | 04_1 |
| Que regarde le modèle ? | cartes d'attention par couche et par tête | 06_2 |
| Où se trompe-t-il ? | négation, ironie, politesse de façade, entités rares, erreurs ASR | 06_2 |

## 16. Démonstration (API et tableau de bord)

Ce sont les seuls fichiers `.py` du projet : FastAPI et Streamlit ne savent pas lancer de notebook.
Ils réutiliseront les fonctions de `05_1_pipeline` en phase 7.

```bash
uvicorn app.api:app --reload          # API : POST /analyze (fichier audio) → JSON
streamlit run app/dashboard.py        # Tableau de bord : transcription, courbe, entités, résumé, chatbot
```

## 17. Méthode de travail en équipe

Détails dans [docs/CONVENTIONS.md](docs/CONVENTIONS.md).

- **Une issue = une branche `feature/<nom>` = une pull request** vers `main`, relue par un autre membre.
- **Un notebook = un responsable** (indiqué dans l'en-tête et dans [docs/ISSUES.md](docs/ISSUES.md)).
  Exceptions : dans `03_0` et `04_0`, chacun ne modifie que la section de sa tâche.
- **`nbstripout`** retire les sorties des notebooks avant chaque commit, ce qui évite la plupart des conflits Git.
- Avant chaque PR : `00_2_tests_globaux` doit être entièrement ✅.
- Code commenté en **français**, noms de variables en **anglais**.
- Figures du rapport : `save_figure(fig, "NN_k_description")` → `reports/figures/`.

**Messages de commit** (recommandé) :
```
feat(02_2): séparation client/agent par canaux stéréo
fix(03_0): montants avec séparateur de milliers
exp(03_1): F1 macro polarité 0.xx après fine-tuning
docs: guide d'annotation
```

## 18. Feuille de route

Objectif : **une semaine**. Détails dans [docs/ROADMAP.md](docs/ROADMAP.md) ; tâches de chacun, jour par jour : [docs/TACHES.md](docs/TACHES.md).

| Jour | Contenu |
|---|---|
| J1 | Dépôt, Colab, jetons ; datasets publics ; guide d'annotation, début de l'annotation |
| J2 | Fin de l'annotation, κ de Cohen ; évaluation de Whisper, séparation client/agent |
| J3 | Sentiments (zero-shot puis fine-tuning), émotions, intentions |
| J4 | Entités, baseline TF-IDF, résumé, Q/R |
| J5 | Pipeline audio → JSON ; expériences comparatives |
| J6 | Interprétabilité, analyse d'erreurs ; API, tableau de bord, rapport |
| J7 | Démo de soutenance, relecture ; chacun réexplique ses notebooks |

**Version minimale à sécuriser d'abord :** le pipeline sur transcriptions de référence, avec sentiments
(zero-shot), entités, résumé et Q/R. Aucune de ces briques ne demande d'entraînement.

## 19. Équipe

| Membre | Lot | Rôle principal | Notebooks | Relit le travail de |
|---|---|---|---|---|
| **Traoré** | 🎧 Lot 1 : Audio et intégration | Transcription, séparation client/agent, pipeline, API, tableau de bord, démo | 00_*, 02_*, 05_1, 07_1, app/ (+ § impact de l'ASR dans 06_1) | Ivan Junior |
| **Ivan Junior** | 💬 Lot 2 : Compréhension | Sentiments, émotions, intentions, baseline TF-IDF, expériences, interprétabilité | 03_0 (§ sentiments, intentions), 03_1, 03_2, 03_4, 03_5, 06_1, 06_2 | Stevy |
| **Stevy** | 📚 Lot 3 : Données, entités et génération | Corpus, coordination de l'annotation, entités, résumé, Q/R | 01_*, 03_0 (§ entités), 03_3, 04_* | Traoré |

**En commun :** relecture des 160 appels synthétiques, annotation d'Accueil UBS (référence annotée par Claude ; un membre annote une partie, seul, pour le κ de Cohen IA / humain), rédaction du rapport (chacun sa partie) et soutenance.

Encadrante : _à compléter_ · Établissement : HESTIM · Année universitaire : 2026–2027

## 20. Références

- Vaswani, A. et al. (2017). *Attention Is All You Need*. NeurIPS.
- Devlin, J. et al. (2019). *BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding*. NAACL.
- Liu, Y. et al. (2019). *RoBERTa: A Robustly Optimized BERT Pretraining Approach*.
- Martin, L. et al. (2020). *CamemBERT: a Tasty French Language Model*. ACL.
- Kamal Eddine, M., Tixier, A. & Vazirgiannis, M. (2021). *BARThez: a Skilled Pretrained French Sequence-to-Sequence Model*. EMNLP.
- Radford, A. et al. (2022). *Robust Speech Recognition via Large-Scale Weak Supervision* (Whisper).
- Bredin, H. (2023). *pyannote.audio 2.1 speaker diarization pipeline*. Interspeech.
- Rajpurkar, P. et al. (2016). *SQuAD: 100,000+ Questions for Machine Comprehension of Text*. EMNLP.
- d'Hoffschmidt, M. et al. (2020). *FQuAD: French Question Answering Dataset*. Findings of EMNLP.
- Lin, C.-Y. (2004). *ROUGE: A Package for Automatic Evaluation of Summaries*.
- Corpus : Allociné (Blard, 2020), MASSIVE (FitzGerald et al., 2022), WikiNER (Nothman et al., 2013),
  OrangeSum (Kamal Eddine et al., 2021), Common Voice (Ardila et al., 2020).

---

<sub>Projet académique — les modèles pré-entraînés sont utilisés avec l'accord de l'encadrante ; les licences des modèles et des corpus sont citées dans le rapport.</sub>
