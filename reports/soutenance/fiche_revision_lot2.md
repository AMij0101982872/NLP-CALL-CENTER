# Fiche de révision — soutenance (Ivan Junior, lot 2 : compréhension)

## 1. Ton pitch en 1 minute

> « Mon lot, c'est la **compréhension** de chaque réplique : la **polarité** (négatif, neutre, positif), l'**émotion** (5 classes) et
> l'**intention** du client (9 classes). J'ai suivi trois étapes. D'abord une **baseline TF-IDF** : 0,94 sur Allociné, mais 0,73 sur nos appels.
> Ensuite un modèle **zero-shot** : excellent sur les avis de films, mais 0,37 sur nos appels, parce qu'il ne connaît pas le « neutre ».
> Enfin le **fine-tuning de CamemBERT** : 0,83 en polarité et 0,57 en intentions grâce à une **perte pondérée** pour les classes rares.
> Sur 38 **vrais appels** (Accueil UBS), CamemBERT est le seul modèle qui reste au-dessus de la classe majoritaire. Enfin, j'ai montré
> les limites : le contexte n'a pas d'effet prouvé, le modèle ne comprend pas l'**ironie**, et une belle carte d'attention ne prouve rien sans contrôle. »

## 2. Les chiffres à connaître par cœur

| Quoi | Chiffre |
|---|---|
| TF-IDF sur Allociné (test) | **0,941** |
| Polarité sur nos appels : TF-IDF / zero-shot / **fine-tuné** | 0,73 / 0,37 / **0,83** |
| Intervalle de confiance du fine-tuné (polarité) | [0,76 ; 0,89] |
| Intentions : TF-IDF / standard / **pondéré** | 0,41 / 0,47 / **0,57** |
| Émotion : CamemBERT / TF-IDF | 0,43 / 0,58 (TF-IDF gagne !) |
| Polarité sur Accueil UBS : fine-tuné / classe majoritaire | **0,50** / 0,32 |
| Intentions sur Accueil UBS : pondéré / classe majoritaire | 0,28 / 0,18 |
| Score global de l'appel : ρ de Spearman (test / UBS) | **0,95** / 0,35 |
| Effet du contexte (polarité, test) | +0,03 [−0,03 ; +0,12] : **pas prouvé** |
| CamemBERT | 12 couches, 12 têtes, 768 dimensions, **110 M** de paramètres, 32 005 sous-mots |
| Données | 160 appels (128 / 16 / 16), 972 répliques d'entraînement ; UBS : 38 appels, 339 répliques |
| Calibration (UBS, seuil 0,7) | 27 erreurs sur 30 interceptées |

## 3. Les 18 questions 🎓 et leurs réponses

**03_4 · TF-IDF**
1. *Pourquoi l'écart de 0,001 entre validation (0,942) et test (0,941) est une bonne nouvelle ?* — On a choisi le modèle sur la validation.
   Si on avait « sur-appris » la validation (trop d'essais), le test serait nettement plus bas. Un écart minuscule montre que le score annoncé est honnête.
2. *Pourquoi « pas mal » est positif alors que « pas » et « mal » sont négatifs ?* — Le bigramme « pas mal » est **une seule colonne** du TF-IDF,
   avec son propre poids appris : dans les critiques, « pas mal » apparaît surtout dans des avis positifs. Le bigramme capte une négation **collée** au mot.
3. *Pourquoi TF-IDF ne comprend pas « Ce film n'est pas mauvais du tout » ?* — Sac de mots : l'ordre est perdu. « pas » et « mauvais » ne sont pas
   collés (« pas mauvais » est un bigramme rare), donc le modèle voit surtout « mauvais » (−12,3) et « pas » (−8,6), deux poids négatifs.

**03_5 · CamemBERT**
4. *Pourquoi 32 000 sous-mots suffisent pour tout le français ?* — Les mots fréquents sont entiers, les rares sont découpés en morceaux fréquents,
   jusqu'aux lettres si besoin. N'importe quel mot peut donc s'écrire avec ces morceaux : aucun mot n'est « inconnu ».
5. *Que veut dire « auto-supervisé » ?* — Personne n'a fait d'étiquettes : on cache des mots du texte (`<mask>`) et le modèle doit les deviner.
   Le texte fournit lui-même la bonne réponse.
6. *Pourquoi les quatre « salée » sont presque identiques à la couche 0, et plus à la couche 12 ?* — La couche 0 est l'embedding du **mot seul**
   (+ sa position) : même mot, même vecteur. Chaque couche d'attention mélange ensuite le vecteur avec ceux des mots voisins (« facture », « soupe ») :
   à la couche 12, le vecteur dépend du **contexte**, donc du sens.

**03_1 · Sentiments**
7. *Pourquoi le zero-shot ne prédit jamais « neutre » ?* — Il a été entraîné sur des **avis notés en étoiles** : un avis est rarement neutre
   (3 étoiles est rare et ambigu). Dans un appel, au contraire, la plupart des répliques sont neutres (« Je vérifie votre dossier »). C'est un **décalage de domaine**.
8. *Sur UBS, exactitude 0,912 contre 0,920 pour « toujours neutre » : pourquoi le fine-tuné est-il meilleur ?* — UBS est neutre à 92 %.
   Répondre toujours « neutre » donne 92 % d'exactitude mais **0** sur positif et négatif. Le F1 macro donne le même poids aux 3 classes :
   0,50 contre 0,32. Le fine-tuné trouve une partie des sentiments, la référence n'en trouve aucun.
9. *ρ = 0,95 mais MAE = 0,41 : comment ?* — ρ de Spearman compare des **rangs** : le modèle met les appels dans le bon ordre, du pire au meilleur.
   La MAE compare des **valeurs** : le modèle dit −0,3 là où la référence dit −1. Bon classement, valeurs écrasées vers 0 (modèle prudent).

**03_2 · Intentions**
10. *Pourquoi le poids de résiliation (3,83) est 10 fois celui de demande d'information (0,36) ?* — $w_c = N / (K \cdot n_c)$ :
    résiliation a 14 exemples, demande d'information 148, environ 10 fois plus. Le poids est inversement proportionnel au nombre d'exemples.
11. *La pondération fait monter le F1 macro mais baisser l'exactitude : comment ?* — Le modèle prédit plus souvent les classes rares :
    il en trouve plus (F1 des rares ↑), mais se trompe un peu plus sur les fréquentes. L'exactitude est dominée par les fréquentes (↓),
    le F1 macro donne le même poids à chaque classe (↑).
12. *Pourquoi choisir le modèle sur la validation et pas sur le test ?* — Si on choisit sur le test, le test sert à décider : il n'est plus
    une mesure **indépendante**, et le score annoncé est trop optimiste. Le test ne sert qu'**une fois**, à la fin.

**06_1 · Expériences**
13. *Pourquoi tirer des appels et pas des répliques dans le bootstrap ?* — Les répliques d'un même appel se ressemblent (même client, même problème) :
    elles ne sont pas indépendantes. Les tirer une par une ferait croire à plus de données et donnerait des intervalles **trop étroits**.
14. *Intervalle [−0,03 ; +0,12] : pourquoi « on ne peut pas conclure » et pas « le contexte ne sert à rien » ?* — L'intervalle contient 0
    **mais aussi** +0,12. Les données sont compatibles avec « aucun effet » comme avec « un effet de 12 points ». Absence de preuve ≠ preuve d'absence :
    il faudrait plus d'appels de test.
15. *Pourquoi TF-IDF bat CamemBERT sur l'émotion, et comment corriger ?* — TF-IDF utilise `class_weight="balanced"`, CamemBERT a été entraîné
    sans pondération : il ne prédit jamais colère ni inquiétude (classes rares). Correction : la même perte pondérée que pour les intentions.

**06_2 · Interprétabilité**
16. *Comment a-t-on prouvé que la tête 3.2 n'est pas une tête de négation ?* — Deux contrôles : (1) sur des phrases **sans négation**, elle regarde
    quand même le mot précédent à 0,997–1,000 ; (2) quand on **intercale** des mots entre « pas » et « mauvais », son attention vers « pas » tombe à 0.
    Elle regarde juste son voisin de gauche : tête **positionnelle**.
17. *Différence entre mot le plus regardé et mot le plus décisif ?* — Le plus **regardé** : le plus grand poids d'attention de `<s>` (corrélation).
    Le plus **décisif** : celui dont la suppression fait le plus baisser la probabilité (occlusion, causalité). Les deux ne coïncident presque jamais
    (Spearman de −0,33 à +0,54).
18. *Le modèle est sous-confiant : pourquoi sa confiance reste utile ?* — Elle **trie** bien : les erreurs ont une confiance plus basse (0,56)
    que les réponses justes (0,72). Même si la valeur absolue est fausse, on peut renvoyer à un humain tout ce qui est sous 0,7.

## 4. Questions probables du jury sur ton lot

- **Formule de TF-IDF ?** $\mathrm{tfidf}(t,d)=\mathrm{tf}(t,d)\cdot\left(\log\frac{1+N}{1+\mathrm{df}(t)}+1\right)$ : fréquent dans le document,
  rare dans le corpus → poids élevé. « le », « est » sont partout → poids faible.
- **Formule de l'attention ?** $\text{softmax}(QK^\top/\sqrt{d_k})\,V$ : chaque token calcule à quel point il « regarde » chaque autre token,
  puis fait la moyenne pondérée de leurs vecteurs. $\sqrt{d_k}$ évite des scores trop grands qui saturent le softmax.
- **Qu'est-ce que le *transfer learning* ?** Réutiliser un modèle pré-entraîné sur une énorme quantité de texte (il connaît déjà le français)
  et l'adapter à notre tâche avec peu de données (972 répliques). Sans pré-entraînement, 972 exemples ne suffiraient pas pour 110 M de paramètres.
- **Pourquoi un taux d'apprentissage si petit (2·10⁻⁵) ?** Pour **ajuster** les connaissances du modèle sans les effacer (*catastrophic forgetting*).
- **Comment éviter le surapprentissage ?** Validation à chaque époque, on garde la **meilleure époque** (`load_best_model_at_end`), *weight decay* 0,01,
  préchauffage du taux d'apprentissage.
- **Pourquoi le F1 macro plutôt que l'exactitude ?** Classes déséquilibrées : l'exactitude récompense la classe majoritaire (UBS : 92 % avec « toujours neutre »).
- **Pourquoi la réplique précédente en contexte ?** « Oui. » ou « Non, toujours pas. » ne se comprennent qu'avec la question. Format paire : `<s> réplique </s></s> contexte </s>`.
- **Que se passe-t-il au chargement : « MISSING classifier » ?** La tête de classification est neuve, initialisée au hasard : c'est normal, c'est elle qu'on entraîne avec le reste.

## 5. Les questions difficiles (et la réponse honnête)

- **« Vos données d'entraînement sont générées par une IA ? »** — Oui, 160 appels générés avec Claude, puis relus et corrigés par l'équipe
  (12 corrections pour mes lots 4 à 6, décisions A à F documentées). C'est pour ça qu'on teste sur de **vrais appels** (Accueil UBS).
- **« Qui a annoté Accueil UBS ? »** — **Claude (IA)**, et on le dit partout. Limite : circularité (même IA que l'entraînement).
  Piste : faire annoter une partie par un humain et mesurer le κ de Cohen.
- **« Pourquoi ne pas avoir réentraîné avec le découpage stratifié ? »** — 5 h sur CPU, pas de GPU local. On a gardé l'ancien découpage et on
  **n'a pas** évalué les anciens modèles sur le nouveau test : 14 appels sur 16 y étaient dans l'ancien entraînement, ce serait de la **fuite de données**.
  Les cas difficiles sont évalués à part, sur la validation.
- **« Une seule graine ? »** — Oui, limite assumée. Le bootstrap mesure l'incertitude due au test, pas à l'entraînement. Piste : 3 graines sur GPU.
- **« Votre modèle comprend-il l'ironie ? »** — Non. « Bravo, vraiment bravo, quatrième coupure » → positif. L'occlusion montre qu'il prend « bravo » au premier degré.

## 6. Les autres lots (à savoir expliquer)

**Lot 3 — Stevy : entités, résumé, questions-réponses**
- **Entités (NER, 03_3)** : schéma **BIO** (B = début, I = intérieur, O = hors entité). F1 **strict** (bornes exactes) ou en **chevauchement**.
  Pré-entraîné 0,72 → fine-tuné **0,89** sur le test ; PRODUIT 0 → 0,70 (type inconnu du modèle de départ). Les montants sont trouvés par une **regex**.
- **Résumé (04_1)** : BARThez (encodeur-décodeur, génère du texte). **ROUGE** = recouvrement de mots avec un résumé de référence
  (ROUGE-1 : mots, ROUGE-2 : paires, ROUGE-L : plus longue sous-suite commune). Fine-tuning : ROUGE-1 **0,26 → 0,53**.
  **Faisceau** (*beam search*) : garde les k meilleures suites au lieu d'une seule (glouton) : ROUGE-L 0,211 → 0,234. Limite : ROUGE compte les mots, pas le sens.
- **Questions-réponses (04_2)** : modèle **extractif** (il recopie un extrait de l'appel : début et fin de la réponse). **Exact Match 0,70, F1 0,88**.
  Limite : il répond toujours, même si la réponse n'est pas dans l'appel → seuil de confiance.

**Lot 1 — Traoré : transcription et pipeline** (⚠️ pas encore de résultats sur `main` au 2026-12-28)
- **Whisper** : encodeur-décodeur Transformer ; l'audio devient un **spectrogramme log-Mel** (image du son), l'encodeur le lit, le décodeur écrit le texte.
- **WER** (*word error rate*) = (substitutions + suppressions + insertions) / nombre de mots de la référence. Plus bas = mieux.
- **Séparation des locuteurs** (diarisation) : qui parle quand ? Par canaux (stéréo), par alternance, ou avec **pyannote** (réseau de neurones).
- **Pipeline (05_1)** : audio → transcription → répliques agent / client → sentiments, intentions, entités → résumé → JSON, puis chatbot.
