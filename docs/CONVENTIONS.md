# Conventions de travail (équipe de 3)

## 1. Deux types de notebooks

| Type | Contenu | Réutilisation | Contrainte |
|---|---|---|---|
| 📚 **Bibliothèque** | Théorie → fonctions → **tests unitaires** | Chargé par d'autres via `%run` | Aucun entraînement ; les modèles ne se chargent qu'au premier appel (`cached`) |
| 🧪 **Expérience** | Données → fine-tuning / évaluation → conclusion | **Jamais** chargé via `%run` | Sauvegarde ses modèles fine-tunés dans `CKPT/` |

Un notebook bibliothèque ne contient **aucun entraînement** : il définit des fonctions, puis les teste.
Les tests qui chargent un modèle commencent par `requires_models()` et ne s'exécutent qu'avec `VOICEMIND_SLOW_TESTS=1`.

## 2. Structure imposée de chaque notebook
1. **En-tête** : numéro, titre, type, phase/issue, responsable, relecteur, objectif, dépendances, produits, sommaire.
2. **Cellule d'initialisation commune** (identique partout, ne pas modifier).
3. **Dépendances** : `%run "{NB}/xx/yy.ipynb"`, uniquement vers des notebooks bibliothèque.
4. **Sections numérotées** (`## 1. …`), avec la théorie en Markdown/LaTeX et une référence bibliographique.
5. **Tests unitaires** (bibliothèque) : des fonctions `test_*` passées à `run_tests(...)`.
6. **Conclusion** (expérience) : résultats, limites, pistes.

## 3. Nommage
- Dossiers `NN_theme/`, fichiers `NN_k_nom.ipynb` : l'ordre de lecture est l'ordre de réalisation.
- Code commenté en français, noms de variables en anglais.
- Identifiants des modèles et hyperparamètres dans `configs/*.yaml`, chargés avec `load_config("nom")`, jamais codés en dur.
- Figures pour le rapport : `save_figure(fig, "NN_k_description")` (enregistrées dans `reports/figures/`).

## 4. Git avec des notebooks
- **Avant tout** : `nbstripout --install` dans le dépôt (les sorties ne sont pas commitées, ce qui évite les conflits).
- **Un notebook = un responsable.** On ne modifie pas le notebook d'un autre membre sans passer par sa PR ou lui en parler.
- Exceptions : `03_comprehension/03_0_modeles_comprehension.ipynb` et `04_generation/04_0_modeles_generation.ipynb`
  contiennent une section par tâche, et chacun ne modifie que la sienne.
- Une issue = une branche `feature/<nom>` = une pull request vers `main`, relue par un autre membre.
- Avant chaque PR : exécuter `00_setup/00_2_tests_globaux.ipynb`, qui doit être entièrement ✅.

## 5. Ce qui reste en `.py`
`app/api.py` (FastAPI) et `app/dashboard.py` (Streamlit), parce que ces outils ne savent pas lancer un notebook.
Ils réutiliseront les fonctions de `05_integration/05_1_pipeline.ipynb` en phase 7.
