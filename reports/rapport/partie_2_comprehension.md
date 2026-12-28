# Partie 2 — Compréhension : sentiments, émotions et intentions

*Responsable : Ivan Junior. Notebooks : `03_4`, `03_5`, `03_1`, `03_2`, `06_1`, `06_2`.*

## 2.1 Objectif

Pour chaque réplique d'un appel, la plateforme doit dire **comment** le locuteur s'exprime et **pourquoi** le client appelle :

| Tâche | Répliques concernées | Classes |
|---|---|---|
| **Polarité** | agent et client | négatif, neutre, positif |
| **Émotion** | agent et client | colère, frustration, satisfaction, inquiétude, neutre |
| **Intention** | client | salutation, identification, demande d'information, réclamation, panne, remboursement, modification, résiliation, suivi de commande |

La polarité de chaque réplique sert aussi à tracer la **courbe de sentiment** de l'appel et à calculer un **score global**.

Notre démarche : partir d'une **baseline classique** (TF-IDF), mesurer ce que donne un Transformer pré-entraîné **sans adaptation** (zero-shot),
puis **fine-tuner CamemBERT** sur nos données, et vérifier chaque gain avec une évaluation rigoureuse et une analyse d'erreurs.

## 2.2 Données et protocole

**Corpus d'entraînement.** 160 appels synthétiques de centre d'appels (7 secteurs, plus un lot de 20 cas difficiles : ironie, sarcasme,
double négation…), générés avec une IA (Claude), pré-annotés, puis **relus et corrigés par l'équipe** (voir `docs/DECISIONS_ANNOTATION.md`).
Le découpage se fait **par appel**, jamais par réplique, pour qu'un même client ne soit pas à la fois en entraînement et en test :

| | Appels | Répliques (polarité, émotion) | Répliques client (intention) |
|---|---|---|---|
| Entraînement | 128 | 972 | 483 |
| Validation | 16 | 120 | 60 |
| Test | 16 | 122 | 61 |

**Test sur de vrais appels.** Les 38 appels du standard de l'Université de Bretagne Sud (*Accueil UBS*, Hugging Face), soit 339 répliques
(158 du client), en **oral réel** transcrit et dans un **autre domaine**. Ces appels ne servent **jamais** à l'entraînement.
⚠️ Leurs étiquettes de référence ont été posées par **Claude (IA)**, comme nos données d'entraînement : une partie du score mesure l'accord
avec cette IA, pas avec un humain (risque de **circularité**, voir § 2.7).

**Métriques.**
- **F1 macro** : la moyenne des F1 de chaque classe, qui donne le même poids aux classes rares. L'exactitude serait trompeuse :
  Accueil UBS est neutre à 92 %.
- La **classe majoritaire** (répondre toujours la classe la plus fréquente) sert de référence minimale.
- **Intervalle de confiance à 95 %** par **bootstrap par appel** : on retire au hasard, avec remise, autant d'appels que le test en contient,
  1 000 fois, et on garde les 95 % de F1 du milieu. On tire des appels et non des répliques, car les répliques d'un même appel ne sont pas indépendantes.
- **Règle d'or :** les réglages et le choix de la meilleure époque se font sur la **validation**. Le test n'est mesuré qu'**une fois**, à la fin.

## 2.3 Méthodes

**Baseline TF-IDF + régression logistique** (`03_4`). Chaque texte devient un vecteur creux de n-grammes pondérés par TF-IDF, classé par une
régression logistique avec `class_weight="balanced"`. Sur le corpus public **Allociné** (200 000 critiques), une échelle de baselines montre
ce qu'apporte chaque ingrédient : sac de mots + Naive Bayes (F1 de validation 0,896), TF-IDF unigrammes (0,925), + bigrammes (0,938),
+ n-grammes de caractères (0,942, mais 15 fois plus lent). Le meilleur modèle obtient **0,941 sur le test**.

**Comprendre CamemBERT avant de l'adapter** (`03_5`). CamemBERT (`almanach/camembert-base`) est un encodeur Transformer de 12 couches,
12 têtes d'attention et 110,6 M de paramètres, pré-entraîné sur 138 Go de français par prédiction de mots masqués. Trois propriétés le
distinguent d'un sac de mots :
- des **sous-mots** (SentencePiece, 32 005 entrées) : une faute de frappe comme « facure » devient `▁fac | ure` au lieu d'être perdue,
  ce qui compte pour les transcriptions automatiques ;
- une lecture **bidirectionnelle** du contexte ;
- des **vecteurs contextuels** : à la dernière couche, « facture salée » est proche de « addition salée » (similarité 0,80, sens *cher*)
  et loin de « eau salée » (0,47, sens *goût*), alors que les quatre « salée » sont presque identiques à l'entrée (0,94 à 1,00).

![Le même mot « salée » selon le contexte](../figures/03_5_salee_contextuel.png)

**Zero-shot** (`03_1`). `cmarkea/distilcamembert-base-sentiment` prédit 1 à 5 étoiles ; on regroupe 1–2 en négatif, 3 en neutre, 4–5 en positif.

**Fine-tuning** (`03_0` : `finetune_classifier`). On ajoute à CamemBERT une tête de classification et on entraîne **tout le modèle** sur
nos étiquettes. L'entrée est la paire *(réplique, réplique précédente)*. Le meilleur modèle est choisi sur le F1 macro de validation.

| Tâche | Taux d'apprentissage | Époques | Paquets | Perte |
|---|---|---|---|---|
| Polarité, émotion | 2·10⁻⁵ | 4 | 16 | entropie croisée |
| Intentions | 3·10⁻⁵ | 15 | 8 | entropie croisée **pondérée** |

Pour les intentions, très déséquilibrées (148 « demande d'information » contre 14 « résiliation » en entraînement), la perte de chaque
classe est multipliée par $w_c = N / (K \cdot n_c)$ : une classe 10 fois plus rare pèse 10 fois plus (0,36 pour demande d'information, 3,83
pour résiliation). Le premier essai (5 époques, paquets de 16, environ 150 pas) **sous-apprenait** (F1 de validation 0,22) : avec 483 exemples,
il faut plus de passages.

## 2.4 Résultats

Le tableau suivant (`06_1`) réunit tous les modèles, sur le test synthétique et sur les vrais appels. Entre crochets : l'intervalle de confiance à 95 %.

| Tâche | Modèle | F1 test synthétique | F1 Accueil UBS |
|---|---|---|---|
| Polarité | classe majoritaire | 0,23 [0,20 ; 0,26] | 0,32 [0,31 ; 0,32] |
| | TF-IDF + régression logistique | 0,73 [0,63 ; 0,80] | 0,35 [0,29 ; 0,41] |
| | DistilCamemBERT zero-shot | 0,37 [0,30 ; 0,42] | 0,10 [0,06 ; 0,13] |
| | CamemBERT fine-tuné, sans contexte | 0,79 [0,68 ; 0,88] | **0,59** [0,48 ; 0,67] |
| | CamemBERT fine-tuné, avec contexte | **0,83** [0,76 ; 0,89] | 0,50 [0,40 ; 0,59] |
| Émotion | classe majoritaire | 0,15 [0,13 ; 0,17] | 0,24 [0,23 ; 0,25] |
| | TF-IDF + régression logistique | **0,58** [0,46 ; 0,65] | 0,23 [0,17 ; 0,29] |
| | CamemBERT fine-tuné | 0,43 [0,36 ; 0,49] | **0,29** [0,24 ; 0,39] |
| Intention | classe majoritaire | 0,05 [0,04 ; 0,08] | 0,18 [0,17 ; 0,31] |
| | TF-IDF + régression logistique | 0,41 [0,27 ; 0,49] | 0,16 [0,12 ; 0,21] |
| | CamemBERT standard | 0,47 [0,35 ; 0,62] | 0,24 [0,18 ; 0,35] |
| | CamemBERT pondéré, sans contexte (**retenu**) | **0,57** [0,37 ; 0,66] | 0,28 [0,21 ; 0,36] |
| | CamemBERT pondéré, avec contexte | 0,51 [0,33 ; 0,67] | **0,29** [0,21 ; 0,38] |

![Comparaison des modèles](../figures/06_1_comparaison_modeles.png)

**Sentiment au niveau de l'appel.** Pour chaque réplique, $v_i = P(\text{positif}) - P(\text{négatif})$ ; le score global est la moyenne des
répliques du client, pondérée par leur position ($w_i = i$), car la fin de l'appel dit si le problème est réglé. Pour l'évaluer, on applique
la même formule aux étiquettes annotées. Sur le test synthétique, le score prédit **range les appels presque dans le même ordre** que la
référence (**ρ de Spearman = 0,95**) : les appels escaladés ou non résolus ont les scores les plus bas (−0,24 à −0,39). La courbe suit la forme
de la référence mais elle est **écrasée** (−0,3 là où la référence vaut −1 ; erreur absolue moyenne 0,41). Sur Accueil UBS, presque tout est
neutre et ρ tombe à 0,35.

![Courbes de sentiment de quatre appels de test](../figures/03_1_courbes_appels.png)

## 2.5 Analyse des résultats

**1. Le fine-tuning est indispensable.** Le zero-shot, excellent sur Allociné (F1 0,978, mais il a été entraîné sur ce type d'avis), tombe
à 0,37 sur nos appels : il ne prédit **jamais** « neutre », alors que la plupart des répliques d'un appel le sont (« Je vérifie votre dossier
tout de suite. » → positif). Après fine-tuning, la polarité atteint 0,83 ; la classe la plus améliorée est « neutre » (F1 de 0 à 0,85).
Les intervalles du zero-shot et du fine-tuné sont très loin de se chevaucher : le gain est solide malgré 16 appels de test.

**2. Le contexte n'a pas d'effet mesurable.** L'écart « avec − sans réplique précédente » est de +0,03 [−0,03 ; +0,12] pour la polarité et
−0,07 [−0,19 ; +0,15] pour les intentions sur le test (bootstrap apparié). Les quatre intervalles (test et UBS) contiennent 0 : on ne peut pas
conclure que le contexte aide. Sur l'oral réel d'UBS, la polarité est même meilleure **sans** contexte (0,59 contre 0,50).

**3. Ce qui compte n'est pas seulement le modèle, mais la pondération des classes rares.** Pour les intentions, la perte pondérée fait passer
le F1 macro de 0,47 à 0,57 : identification de 0,33 à 0,67, remboursement de 0,50 à 0,80, résiliation de 0 à 0,50, au prix d'une baisse sur
les classes fréquentes (réclamation de 0,86 à 0,69). Inversement, pour l'**émotion**, entraînée sans pondération, CamemBERT ne prédit
**jamais** colère ni inquiétude, et TF-IDF, pondéré, fait mieux (0,58 contre 0,43).

**4. Sur de vrais appels, CamemBERT est le seul modèle qui tienne.** Tous les modèles baissent sur Accueil UBS (oral réel, autre secteur).
TF-IDF tombe au niveau de la classe majoritaire (polarité 0,35 contre 0,32 ; intentions 0,16 contre 0,18), le zero-shot en dessous ;
CamemBERT reste nettement au-dessus (polarité 0,50 à 0,59 ; intentions 0,28). Les sous-mots et le pré-entraînement le rendent plus
robuste à un vocabulaire nouveau. Son exactitude en polarité (0,912) est pourtant légèrement inférieure à celle de « toujours neutre »
(0,920) : c'est l'exemple type où seul le F1 macro permet de juger.

## 2.6 Interprétabilité et analyse d'erreurs

**L'attention doit être contrôlée** (`06_2`). Dans « Ce n'est pas mauvais du tout. », la tête 2 de la couche 3 relie « mauvais » à « pas »
avec un poids de 0,999, ce qui ressemble à une tête de négation. Un **contrôle** montre que non : elle regarde le token précédent même sans
négation (0,997 à 1,000), et son attention vers « pas » tombe à 0,000 dès qu'un mot s'intercale (« pas vraiment si mauvais »).
C'est une **tête positionnelle**.

![Têtes d'attention « mauvais » → « pas »](../figures/06_2_tetes_negation.png)

**L'attention n'est pas une explication.** On compare ce que regarde le token de classification `<s>` avec l'**occlusion**, qui mesure la
baisse de probabilité quand on retire chaque mot. La corrélation de Spearman entre les deux va de −0,33 à +0,54 selon la phrase :
le mot le plus regardé n'est presque jamais le plus décisif (Jain et Wallace, 2019). L'occlusion révèle aussi une vraie faiblesse :
le modèle **ne comprend pas l'ironie**. « Bravo, vraiment bravo, quatrième coupure de la semaine. » est prédit positif (0,63), car
« bravo » est pris au premier degré. La négation et la politesse mêlée de colère sont, elles, bien classées.

![Attention et occlusion sur six phrases pièges](../figures/06_2_attention_vs_occlusion.png)

**Où le modèle se trompe-t-il ?** Sur Accueil UBS (8,8 % d'erreurs en polarité), les répliques avec **négation** (17,1 %), en **oral**
(« euh », « ben », « ouais » : 15,1 %) ou **courtes** (17,5 %) se trompent environ deux fois plus. L'erreur dominante est de **rater** un
sentiment (positif → neutre, négatif → neutre) plutôt que d'en inventer un. Pour les intentions, le modèle voit des **réclamations** et des
**modifications** dans des demandes d'étudiants : il a appris une **corrélation du domaine** (dans nos appels télécom, banque, énergie, un
client qui parle d'un problème se plaint presque toujours), pas l'intention elle-même.

**Cas difficiles.** Sur les 34 répliques des 5 appels pièges hors entraînement (validation), CamemBERT a 88 % d'exactitude contre 74 % pour
TF-IDF. Mais le F1 macro est le même (0,61), et 5 appels ne suffisent pas à conclure.

**Calibration.** Le modèle est **sous-confiant** (courbe au-dessus de la diagonale, erreur de calibration ECE de 0,17 à 0,21), mais il est
moins sûr quand il se trompe (confiance moyenne 0,56 sur les erreurs UBS, contre 0,72 sur les réponses justes). Utilisation pratique :
avec un seuil de 0,7, on enverrait 35 % des répliques UBS à un humain, on intercepterait 27 erreurs sur 30, et le reste serait juste à 98,6 %.

![Calibration de la polarité](../figures/06_2_calibration.png)

## 2.7 Limites

- **Petit test synthétique** : 16 appels (61 répliques client pour les intentions), d'où des intervalles de confiance larges ; une seule
  graine d'entraînement (le bootstrap mesure l'incertitude due au test, pas à l'entraînement).
- **Découpage** : les modèles ont été entraînés avec un découpage aléatoire où le test ne contient ni appel d'assurance ni cas difficile.
  L'équipe a ensuite adopté un découpage stratifié par lot, mais un réentraînement complet (environ 5 h sur CPU) n'a pas été possible ;
  les cas difficiles sont donc évalués à part, sur la validation.
- **Données synthétiques** : le modèle a appris le style des appels écrits par une IA, ce qui explique une partie de la chute sur l'oral réel.
- **Circularité de l'annotation** : les étiquettes d'entraînement et celles d'Accueil UBS viennent de la même IA. Une annotation humaine
  d'une partie d'UBS permettrait de mesurer l'accord IA / humain (κ de Cohen).
- **Choix d'annotation** : pour l'agent, la polarité suit le ton de la nouvelle annoncée (un refus est négatif), ce qui s'écarte de la
  définition « attitude du locuteur, pas sujet » de la grille (décision D).

## 2.8 Conclusion et pistes

Le fine-tuning de CamemBERT apporte un gain net et prouvé sur la polarité (0,37 → 0,83 face au zero-shot), et c'est le seul modèle qui
reste au-dessus de la référence sur de vrais appels. Mais l'évaluation montre que le gain dépend autant du **traitement des classes rares**
que du modèle lui-même, que le **contexte** n'a pas d'effet prouvé, et que l'**ironie** et l'**oral réel** restent les principales faiblesses.

Pistes, par ordre de priorité :
1. une perte pondérée pour l'émotion ;
2. un réentraînement avec le découpage stratifié et 3 graines, sur GPU (environ 45 min par graine sur Colab) ;
3. des appels oraux réels et des exemples d'ironie à l'entraînement ;
4. le renvoi à un humain des prédictions peu sûres (seuil 0,7) ;
5. une annotation humaine partielle d'Accueil UBS.

## Références

- Devlin, J., Chang, M.-W., Lee, K., Toutanova, K. (2019). *BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding*. NAACL.
- Martin, L. et al. (2020). *CamemBERT: a Tasty French Language Model*. ACL.
- Vaswani, A. et al. (2017). *Attention Is All You Need*. NeurIPS.
- Kudo, T., Richardson, J. (2018). *SentencePiece: A simple and language independent subword tokenizer and detokenizer*. EMNLP.
- Jain, S., Wallace, B. C. (2019). *Attention is not Explanation*. NAACL.
- Guo, C., Pleiss, G., Sun, Y., Weinberger, K. Q. (2017). *On Calibration of Modern Neural Networks*. ICML.
- Efron, B., Tibshirani, R. (1993). *An Introduction to the Bootstrap*. Chapman & Hall.
- Modèles Hugging Face : `almanach/camembert-base`, `cmarkea/distilcamembert-base-sentiment`.
- Corpus : Allociné (`tblard/allocine`, Hugging Face) ; Accueil UBS (`BrunoHays/Accueil_UBS`, Hugging Face).
