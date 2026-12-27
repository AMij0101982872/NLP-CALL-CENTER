# Données d'appels VoiceMind AI

Ce dossier est versionné dans Git (texte uniquement, pas d'audio). Il est produit par `notebooks/01_donnees/01_2_jeu_centre_appels.ipynb`.

| Fichier | Contenu | Rôle |
|---|---|---|
| `brouillons/lot_*.txt` | 160 appels **synthétiques** (générés avec une IA, pré-annotés), format dans `brouillons/FORMAT.md` | source à relire et corriger |
| `calls.jsonl` | export des brouillons validés | entraînement / validation |
| `annotations/accueil_ubs_<prénom>.csv` | feuille d'annotation de chaque membre (vrais appels) | annotation indépendante, κ de Cohen |
| `accueil_ubs.jsonl` | vote majoritaire des 3 feuilles | **test final** sur de vrais appels |

**Ne jamais modifier `calls.jsonl` ni `accueil_ubs.jsonl` à la main** : corriger les brouillons ou les feuilles, puis réexécuter 01_2.

## Sources et licences
- Appels synthétiques : rédigés pour le projet ; entreprises et personnes **fictives**.
- Accueil UBS : Jean-Yves Antoine (2016). *Accueil_UBS* [Corpus]. ORTOLANG, v1, https://hdl.handle.net/11403/sldr000890/v1,
  version filtrée [`BrunoHays/Accueil_UBS`](https://huggingface.co/datasets/BrunoHays/Accueil_UBS). Licence **CC BY-SA 4.0** :
  les transcriptions et nos annotations dérivées sont partagées sous la même licence.
