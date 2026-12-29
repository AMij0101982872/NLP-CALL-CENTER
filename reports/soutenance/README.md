# Soutenance VoiceMind AI : plan et répartition

> 📣 **Message pour Ivan Junior et Traoré (Stevy, 29/12/2026).** Mes diapositives du lot 3 sont prêtes :
> `lot3_stevy.pptx`. Il y a 10 diapositives, avec des notes d'oral sous chacune et des graphiques PowerPoint modifiables.
> Il reste vos diapositives, l'introduction, la démo et la conclusion commune. Reprenez la même charte pour que l'ensemble
> soit homogène (détails ci-dessous), puis on fusionne le tout en un seul fichier.

## Déroulé proposé (environ 20 minutes + questions)

| Ordre | Partie | Qui | Durée | Fichier | État |
| --- | --- | --- | --- | --- | --- |
| 1 | Introduction : le problème, la chaîne audio → JSON, le cadre « modèles pré-entraînés » | Traoré | 2 min | `intro_architecture.pptx` | ☐ à faire |
| 2 | Lot 1 : transcription (Whisper, WER), séparation des locuteurs, pipeline | Traoré | 4 min | `lot1_traore.pptx` | ☐ à faire |
| 3 | Lot 2 : sentiments, émotions, intentions, TF-IDF contre CamemBERT, interprétabilité | Ivan Junior | 5 min | `lot2_ivan.pptx` | ☐ à faire |
| 4 | Lot 3 : données, entités, résumé, questions-réponses | Stevy | 5 min | `lot3_stevy.pptx` | ✅ prêt |
| 5 | Démo en direct (tableau de bord Streamlit), avec une vidéo de secours | Traoré | 3 min | `07_1_demo_soutenance` | ☐ à faire |
| 6 | Conclusion commune : résultats clés, limites, perspectives | les 3 | 1 min | à fusionner | ☐ à faire |

Chacun doit savoir répondre aux questions sur **les 3 lots**. Les fiches de révision servent à ça : `fiche_revision_lot2.md` (Ivan Junior),
la fiche du lot 3 (Stevy, à partager), et celle du lot 1 reste à écrire (Traoré).

## Charte graphique (celle de `lot3_stevy.pptx`)

- Format 16:9. Titres en **Cambria** gras, texte en **Calibri**, 14 pt minimum.
- Couleurs :

| Rôle | Code | Usage |
| --- | --- | --- |
| Bleu nuit | `0B2545` | fond des diapositives de titre et de conclusion, titres |
| Orange | `F47230` | accent : « fine-tuné », chiffres clés |
| Bleu | `257DE0` | « pré-entraîné » |
| Vert | `00A896` | résultat positif, test réel |
| Gris clair | `EEF2F7` | fond des cartes |

- Un message par diapositive, sous forme de titre qui énonce le résultat (par exemple « Entités : le fine-tuning fait passer le F1 de 0,70 à 0,89 »).
- Les chiffres viennent des conclusions des notebooks. Le texte d'oral va dans les notes, pas sur la diapositive.
