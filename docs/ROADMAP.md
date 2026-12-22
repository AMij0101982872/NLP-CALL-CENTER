# Feuille de route (option C : modèles pré-entraînés, objectif 1 semaine)

| Jour | Phase | Contenu | Notebooks |
|---|---|---|---|
| J1 | 1. Préparation · 2. Données | Dépôt, Colab, jetons ; datasets publics ; guide d'annotation, début de l'annotation | 00_*, 01_* |
| J2 | 2. Données · 3. Transcription | Fin de l'annotation (à 3), κ de Cohen ; évaluation de Whisper, séparation client/agent | 01_2, 02_* |
| J3 | 4. Compréhension | Sentiments (zero-shot puis fine-tuning), émotions, intentions | 03_0 à 03_2 |
| J4 | 4. Compréhension · génération | Entités, baseline TF-IDF, résumé, Q/R | 03_3, 03_4, 04_* |
| J5 | 5. Intégration · 6. Expériences | Pipeline audio → JSON ; comparaisons | 05_1, 06_1 |
| J6 | 6. Expériences · 7. Démo | Interprétabilité, erreurs ; API, tableau de bord, rapport | 06_2, app/, reports/ |
| J7 | 7. Rendu | Démo de soutenance, relecture, chacun réexplique ses notebooks | 07_1 |

Version minimale à sécuriser d'abord : pipeline sur transcriptions de référence avec sentiments (zero-shot),
entités, résumé et Q/R. Ces briques ne demandent **aucun entraînement**. On ajoute ensuite le fine-tuning
(sentiments, intentions) et la transcription audio.

Entraînements nécessaires (GPU T4) : polarité ~30 min, émotion ~10 min, intentions ~15 min, entités (facultatif) ~20 min.
Whisper, BARThez et CamemBERT-QA s'utilisent tels quels.
