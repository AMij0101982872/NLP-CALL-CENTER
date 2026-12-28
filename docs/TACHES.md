# 📋 Répartition des tâches — VoiceMind AI

> Objectif : **projet terminé en 7 jours (J1 → J7)**. Cochez les cases (`[x]`) au fur et à mesure, puis commitez ce fichier.
> Chaque tâche = une issue (voir [ISSUES.md](ISSUES.md)) = une branche `feature/<nom>` = une pull request relue.

| Membre | Lot | Relit le travail de |
|---|---|---|
| **Traoré** | 🎧 Lot 1 : Audio et intégration | Ivan Junior |
| **Ivan Junior** | 💬 Lot 2 : Compréhension | Stevy |
| **Stevy** | 📚 Lot 3 : Données, entités et génération | Traoré |

---

## ✅ Quand une tâche est-elle « terminée » ?
Une tâche n'est cochée que si **les 5 conditions** sont remplies :
1. Le notebook s'exécute de haut en bas sans erreur (sur Colab ou en local).
2. Ses tests sont ✅ dans `00_2_tests_globaux` (pour les notebooks 📚).
3. La section **Conclusion** est remplie avec les chiffres obtenus (pour les notebooks 🧪).
4. Les figures utiles au rapport sont enregistrées avec `save_figure(...)`.
5. La pull request a été **relue et validée** par le relecteur.

---

## 🤝 Tâches communes (les 3)

| Jour | Tâche | Fait |
|---|---|---|
| J1 | Lire `README.md`, `CLAUDE.md` et `docs/CONVENTIONS.md` | ☐ Traoré ☐ Ivan Junior ☐ Stevy |
| J1 | Créer son compte Hugging Face et son jeton ; tester `00_0_demarrage_colab` | ☐ Traoré ☐ Ivan Junior ☐ Stevy |
| J1 | Exécuter `nbstripout --install` après le clonage | ☐ Traoré ☐ Ivan Junior ☐ Stevy |
| J1–J2 | **Relire et corriger les appels synthétiques** (`data/call_center/brouillons/`) : Traoré lots 1–3, Ivan Junior lots 4–6, Stevy lots 7–8 | ☐ Traoré ✅ Ivan Junior ✅ Stevy |
| J2 | ~~Annoter les 339 répliques~~ : la référence d'Accueil UBS est annotée par **Claude** (`accueil_ubs_claude.csv`). Conseillé : un membre annote les **~60 premières** dans sa feuille avec `01_4_annotation_rapide`, sans regarder celle de Claude (κ IA / humain) | ☐ Ivan Junior ou Stevy ou Traoré |
| J6 | Rédiger sa partie du rapport (`reports/rapport/`) | ☐ Traoré ☐ Ivan Junior ☐ Stevy |
| J7 | Répétition de la soutenance : chacun présente son lot | ☐ Traoré ☐ Ivan Junior ☐ Stevy |
| J7 | Chacun sait expliquer **les 3 lots** (questions du jury) | ☐ Traoré ☐ Ivan Junior ☐ Stevy |

**Point d'équipe quotidien (10 min) :** ce que j'ai fini, ce que je fais aujourd'hui, ce qui me bloque.

---

## 🎧 Traoré — Lot 1 : Audio et intégration

**Mission :** faire passer un appel de l'audio au JSON, et le montrer dans la démo.

### Tâches
| Jour | Tâche | Notebook / fichier | Issue | Fait |
|---|---|---|---|---|
| J1 | Créer le dépôt GitHub, inviter Ivan Junior et Stevy, protéger `main` (PR obligatoire) | — | #1 | ☐ |
| J1 | Vérifier `00_0_demarrage_colab` et `00_1_commun` sur Colab (GPU, Drive, cache HF) | 00_0, 00_1 | #1 | ☐ |
| J1 | Rassembler 5 à 10 fichiers audio d'appels de test (enregistrés par l'équipe, stéréo si possible) | `data/call_center/audio/` | #4 | ☐ |
| J2 | Transcrire les fichiers de test avec Whisper ; vérifier les horodatages | 02_1 | #4 | ☐ |
| J2 | Séparation client / agent : tester `channels`, `alternate` et, si possible, `pyannote` | 02_2 | #5 | ☐ |
| J3 | Évaluer Whisper tiny / base / small / medium : WER + temps → choisir le modèle | 02_3 | #4 | ☐ |
| J4 | Pipeline : `analyze_transcript` sur les appels de test, puis `analyze_call` sur l'audio | 05_1 | #13 | ☐ |
| J5 | Brancher les modèles fine-tunés d'Ivan Junior et vérifier que `warnings` est vide | 05_1 | #13 | ☐ |
| J5 | API FastAPI : `POST /analyze` → JSON | `app/api.py` | #16 | ☐ |
| J6 | Tableau de bord Streamlit : transcription, courbe de sentiment, entités, résumé, chatbot | `app/dashboard.py` | #17 | ☐ |
| J6 | Expérience : impact des erreurs de transcription (§ 6 de 06_1) | 06_1 | #14 | ☐ |
| J7 | Démo de soutenance prête à projeter (prévoir une vidéo de secours) | 07_1 | #18 | ☐ |

### Ce que tu fournis aux autres
- **J2 → Ivan Junior :** les transcriptions Whisper des appels de test, pour mesurer l'impact de l'ASR.
- **J5 → tous :** le pipeline qui tourne de bout en bout, que tout le monde peut tester.

### Ce que tu dois savoir expliquer à la soutenance
- Comment Whisper transforme l'audio en texte : spectrogramme log-Mel, encodeur-décodeur, fenêtres de 30 s.
- Ce que mesure le WER, et pourquoi on normalise le texte avant de le calculer.
- Les 3 méthodes de séparation client / agent, leurs limites, et le choix retenu.
- Le chemin d'un appel dans le pipeline, et le format du JSON.

---

## 💬 Ivan Junior — Lot 2 : Compréhension

**Mission :** adapter CamemBERT au service client et prouver ce qu'il apporte.

### Tâches
| Jour | Tâche | Notebook | Issue | Fait |
|---|---|---|---|---|
| J1 | Baseline TF-IDF + régression logistique sur **Allociné** (lien avec les TP 2 et 3) | 03_4 | #10 | ✅ |
| J1 | Comprendre la tokenisation en sous-mots et les embeddings contextuels de CamemBERT | 03_5 | #6 | ✅ |
| J2 | Référence **zero-shot** (DistilCamemBERT ★) sur Allociné, puis sur les premiers appels annotés | 03_1 | #6 | ✅ |
| J3 | **Fine-tuning de la polarité** : Allociné (facultatif) puis nos appels → `checkpoints/sentiment/polarity` | 03_1 | #6 | ✅ |
| J3 | **Fine-tuning de l'émotion** → `checkpoints/sentiment/emotion` | 03_1 | #7 | ✅ |
| J4 | Courbe de sentiment et score global sur les appels de test (figure pour le rapport) | 03_1 | #7 | ✅ |
| J4 | **Fine-tuning des intentions** → `checkpoints/intent/camembert` | 03_2 | #8 | ✅ |
| J4 | Baseline TF-IDF sur nos appels (polarité + intentions) | 03_4 | #10 | ✅ |
| J5 | Expériences : zero-shot vs fine-tuné, avec / sans contexte, TF-IDF vs CamemBERT | 06_1 | #14 | ✅ |
| J6 | Cartes d'attention (négation, ironie) + typologie des erreurs | 06_2 | #15 | ✅ |
| J6 | Évaluation finale sur le jeu de test (**une seule fois**) : F1 macro, matrices de confusion | 03_1, 03_2 | #6–#8 | ✅ |

### Ce que tu fournis aux autres
- **J3–J4 → Traoré :** les modèles fine-tunés dans `checkpoints/` (sur le Drive partagé), utilisés par le pipeline.
- **J5 → tous :** le tableau des résultats comparatifs pour le rapport.

### Ce que tu dois savoir expliquer à la soutenance
- TF-IDF : formule, et pourquoi c'est une baseline solide en classification.
- Ce que sont les sous-mots, et pourquoi CamemBERT les utilise.
- Ce que fait l'attention, et ce que montrent les cartes d'attention.
- Le *transfer learning* : pourquoi un modèle pré-entraîné s'adapte avec si peu de données.
- Le fine-tuning en pratique : taux d'apprentissage, nombre d'époques, surapprentissage, choix du meilleur modèle sur la validation.
- Pourquoi on utilise le F1 macro plutôt que l'accuracy quand les classes sont déséquilibrées.
- L'apport du contexte (réplique précédente) et l'analyse des erreurs.

---

## 📚 Stevy — Lot 3 : Données, entités et génération

**Mission :** fournir les données à l'équipe, extraire les informations clés, produire le résumé et les réponses.

### Tâches
| Jour | Tâche | Notebook | Issue | Fait |
|---|---|---|---|---|
| J1 | Relire le guide d'annotation de 01_2 (§ 3) et la liste figée des 9 intentions ; le présenter à l'équipe | 01_2 | #3 | ☐ |
| J1 | Relire et fusionner la branche `feature/donnees-appels` (160 appels synthétiques + feuilles Accueil UBS) | 01_2 | #3 | ☐ |
| J1 | Charger les corpus publics et les décrire (statistiques, figures) | 01_1, 01_3 | #2 | ☐ |
| J2 | **Réexécuter 01_2 après les corrections → `calls.jsonl`** ; `accueil_ubs.jsonl` (référence : feuille de Claude) ; κ de Cohen sur les répliques annotées en commun avec un humain | 01_2 | #3 | ☐ |
| J2 | Découpage train / val / test **par appel** (graine fixe, partagé avec l'équipe) | 01_3 | #3 | ☐ |
| J3 | Entités : évaluer CamemBERT-NER + regex des montants sur nos appels (F1 par type) | 03_0 (§ entités), 03_3 | #9 | ☐ |
| J3 | Résumé : ROUGE sur OrangeSum (vérification), puis sur nos appels | 04_0, 04_1 | #11 | ☐ |
| J4 | Résumé : comparer glouton et faisceau (`num_beams` 1 / 2 / 4 / 8) | 04_1 | #11 | ☐ |
| J4 | Chatbot Q/R : Exact Match et F1 sur les questions de nos appels | 04_0, 04_2 | #12 | ☐ |
| J5 | Facultatif : fine-tuning des entités (ajout de PRODUIT) ou du résumé | 03_3, 04_1 | #9, #11 | ☐ |
| J5 | Exemples qualitatifs (bons et mauvais résumés et réponses) pour le rapport | 04_1, 04_2 | #11, #12 | ☐ |
| J6 | **Assembler le rapport** (structure, parties de chacun, bibliographie) | `reports/rapport/` | #18 | ☐ |

### Ce que tu fournis aux autres
- **J1 → tous :** le guide d'annotation et le modèle JSONL.
- **J2 (au plus tard en fin de journée) → Ivan Junior et Traoré :** `calls.jsonl` et le découpage train / val / test. **C'est la dépendance la plus critique de la semaine.**

### Ce que tu dois savoir expliquer à la soutenance
- Comment le jeu de données a été construit et annoté, et ce que signifie le κ de Cohen obtenu.
- Pourquoi on découpe **par appel** (fuite de données).
- La NER : étiquetage de tokens, schéma BIO, et pourquoi les montants passent par une regex.
- Le résumé : encodeur-décodeur, recherche en faisceau, ROUGE et ses limites.
- Le Q/R extractif : scores de début et de fin, fenêtres glissantes, Exact Match et F1.

---

## 🔗 Dépendances entre les membres (à surveiller au point quotidien)

```
J1  Stevy ── guide d'annotation ──────────▶ Claude annote UBS (+ un membre en partie, pour le κ)
J2  Stevy ── calls.jsonl + découpage ─────▶ Ivan Junior (fine-tuning)  ·  Traoré (pipeline)
J2  Traoré ── transcriptions Whisper ─────▶ Ivan Junior (impact de l'ASR)
J3–J4  Ivan Junior ── modèles fine-tunés ─▶ Traoré (pipeline)
J5  Traoré ── pipeline de bout en bout ───▶ tous (démo, rapport)
J6  les 3 ── parties du rapport ──────────▶ Stevy (assemblage)
```

**En cas de retard :**
- Si `calls.jsonl` n'est pas prêt à J2, Ivan Junior continue sur Allociné et Traoré travaille sur l'appel d'exemple (`SAMPLE_TURNS`).
- Si un modèle fine-tuné manque, le pipeline utilise le modèle zero-shot et le signale dans `warnings` : la démo fonctionne quand même.
- Si l'audio pose problème, la démo se fait sur des transcriptions de référence.
