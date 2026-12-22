# VoiceMind AI — instructions pour Claude Code

## Le projet
Plateforme NLP d'analyse des conversations de centres d'appels : transcription, sentiments
(polarité, émotion, aspect), intentions, entités nommées, résumé et chatbot de questions-réponses.
Projet de cours NLP (HESTIM, équipe de 3 : Ivan Junior, Stevy, Traoré) : le but est de mettre en avant le NLP,
en assemblant, en adaptant et en évaluant des Transformers pré-entraînés.

## Cadre (mis à jour le 2026-12-22 : modèles pré-entraînés autorisés par la professeure)
- Le projet utilise des **modèles pré-entraînés** Hugging Face, adaptés (fine-tuning) et évalués par l'équipe :
  Whisper (transcription), CamemBERT (sentiments, émotions, intentions), CamemBERT-NER (entités),
  BARThez (résumé), CamemBERT-QA (questions-réponses), pyannote (séparation des locuteurs, facultatif).
- Les identifiants des modèles sont dans `configs/*.yaml`, jamais codés en dur.
- La valeur ajoutée de l'équipe doit rester visible : jeu centre d'appels annoté, fine-tuning, pipeline,
  évaluation rigoureuse (métriques, baseline TF-IDF, comparaisons), interprétabilité et analyse d'erreurs.
- Utiliser des API compatibles `transformers` v4 et v5 : pas de pipeline `summarization` ni `question-answering`
  (supprimés en v5) ; passer par `AutoModelFor...` + `generate()` / logits.

## Conventions
- Tout le code est en notebooks `.ipynb` dans `notebooks/NN_theme/NN_k_nom.ipynb` (plus de `src/` ni de `tests/`).
  Seule exception : `app/` (FastAPI, Streamlit) reste en `.py`.
- Notebooks 📚 « bibliothèque » (fonctions + tests, réutilisés via `%run`, modèles chargés au premier appel via `cached`)
  et notebooks 🧪 « expérience » (entraînement/évaluation, jamais appelés via `%run`). Détails : `docs/CONVENTIONS.md`.
- Chaque notebook commence par l'en-tête standard + la cellule d'initialisation commune (`00_setup/00_1_commun.ipynb`).
- Les hyperparamètres sont dans `configs/*.yaml` (`load_config`).
- Données et checkpoints hors Git : `data/` et `checkpoints/` (sur Google Drive en Colab).
- Chaque brique a ses tests dans la section « Tests unitaires » de son notebook (`run_tests`) ; les tests qui
  chargent des modèles commencent par `requires_models()` (activés avec `VOICEMIND_SLOW_TESTS=1`) ;
  `00_setup/00_2_tests_globaux.ipynb` les exécute tous.
- Code commenté en français, noms de variables en anglais.
- Équipe de 3 : un notebook = un responsable ; une issue = une branche `feature/<nom>` = une pull request vers `main`.

## Ordre de réalisation
Voir `docs/ROADMAP.md` : données → transcription → compréhension → génération → pipeline → expériences → démo.
