# Rapport VoiceMind AI : plan, répartition et état d'avancement

> 📣 **Message pour Ivan Junior et Traoré (Stevy, 29/12/2026).** La partie du lot 3 est rédigée :
> `lot3_donnees_entites_generation.md`. Il reste à rédiger vos parties et les sections communes (tableau ci-dessous),
> puis à finir les tâches techniques encore ouvertes (en bas de page). Merci de cocher ce qui est fait dans ce fichier.

## Plan du rapport

| § | Section | Fichier | Rédaction | État |
| --- | --- | --- | --- | --- |
| 0 | Résumé, introduction (contexte, objectifs, cadre « modèles pré-entraînés ») | `00_introduction.md` | les 3 (à se répartir) | ☐ à faire |
| 1 | Architecture : du fichier audio au JSON (schéma du pipeline) | `01_architecture.md` | Traoré | ☐ à faire |
| 2 | **Lot 1 : transcription et intégration** (Whisper, WER, séparation des locuteurs, pipeline, API, tableau de bord) | `lot1_audio_integration.md` | Traoré | ☐ à faire |
| 3 | **Lot 2 : compréhension** (sentiments, émotions, intentions, baseline TF-IDF, comparaisons, interprétabilité) | `lot2_comprehension.md` | Ivan Junior | ☐ à faire |
| 4 | **Lot 3 : données, entités, résumé, questions-réponses** | `lot3_donnees_entites_generation.md` | Stevy | ✅ rédigé |
| 5 | Démonstration (captures du tableau de bord, exemple d'appel analysé) | `05_demo.md` | Traoré | ☐ à faire |
| 6 | Conclusion générale, limites communes, perspectives | `06_conclusion.md` | les 3 | ☐ à faire |
| — | Bibliographie commune (fusion des références de chaque partie) | `references.md` | Stevy (assemblage) | ☐ quand les parties sont prêtes |

## Consignes communes (pour que l'assemblage soit simple)

- Un fichier **Markdown** par partie, dans ce dossier. Les figures vont dans `figures/`. Elles sont versionnées ici, car `reports/figures/*.png` est ignoré par Git : copiez-y celles de vos notebooks.
- Le même déroulé pour chaque brique : **méthode → mesure → résultats (tableau) → analyse des erreurs → limites**.
- Les chiffres sont ceux des **conclusions des notebooks**. Une figure numérotée a toujours sa légende.
- Les références sont au format *Auteur (année)* dans le texte, avec la liste complète en fin de partie : elle sera fusionnée dans `references.md`.
- Le style est rédigé, à la première personne du pluriel (« nous »), et chaque limite est dite clairement.
- Repères de longueur : 5 à 8 pages par lot, 1 à 2 pages pour l'introduction, la conclusion et la démo.

## Tâches techniques encore ouvertes (état au 29/12/2026)

### Traoré (lot 1)
- [ ] **02_3** : évaluation de Whisper (WER tiny / base / small / medium + temps). 3 TODO, conclusion vide.
- [ ] **06_1 § 6** : impact des erreurs de transcription sur les analyses. 2 TODO, conclusion vide.
- [ ] **07_1** : démo de soutenance. 1 TODO, conclusion vide ; prévoir aussi une vidéo de secours.
- [ ] **app/api.py** : 1 TODO.
- [ ] **Pipeline 05_1** : brancher les modèles fine-tunés. Ceux du lot 3 ne sont pas sur GitHub et sont à régénérer **sur Colab**, pour qu'ils arrivent dans le Drive (une minute sur GPU chacun) :
  - entités : section 2 de `03_3` → `CKPT/ner/camembert` ;
  - résumé : section 4 de `04_1` → `CKPT/summary/barthez`.

  `extract_entities`, `summarize` et `summarize_call` utilisent automatiquement ces modèles s'ils existent.
- [ ] Relire les pull requests de Stevy (relecteur du lot 3) : n° 1 à 8.

### Ivan Junior (lot 2)
- [ ] Rédiger `lot2_comprehension.md` (les conclusions des notebooks 03_x et 06_x sont prêtes).
- [ ] Vérifier que les modèles de sentiment et d'intention ont été réentraînés avec le **découpage stratifié** (décision F, `docs/DECISIONS_ANNOTATION.md`).

### Stevy (lot 3)
- [ ] **κ de Cohen** : annoter environ 60 répliques d'Accueil UBS avec `01_4_annotation_rapide`, sans regarder la feuille de Claude, puis compléter la conclusion de `01_2` et le § 6 de la partie lot 3.
- [ ] Assembler le rapport final quand les parties sont prêtes.

### Les 3
- [ ] Présentation : chacun prépare ses diapositives (voir `reports/soutenance/README.md`).
- [ ] Répétition. Chacun doit savoir expliquer **les 3 lots** (questions du jury).
