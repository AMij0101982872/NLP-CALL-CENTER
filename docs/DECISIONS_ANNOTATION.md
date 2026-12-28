# Décisions d'annotation à trancher (brouillons synthétiques)

Relecture des lots 7 (santé) et 8 (cas difficiles) par Stevy, le 2026-12-28. Pendant cette relecture, 5 choix d'annotation sont apparus (A à E), plus une question sur le découpage (F).
Ils reviennent **dans les 8 lots** et la grille (01_2 §3) ne les tranche pas, ou les tranche autrement.
Corriger un seul lot rendrait le corpus incohérent. Il faut donc **décider ensemble**, appliquer la règle aux 8 lots
d'un coup, puis l'écrire dans la grille.

**À faire :** Ivan Junior et Traoré, répondez dans la pull request ou complétez la ligne « Décision » de chaque point (A à F).

## Application (Stevy, 2026-12-28) : étape 1 du plan de F faite

| Point | Appliqué | Où |
|---|---|---|
| A | 13 pourcentages retirés des entités | lots 2, 3, 4, 5, 6, 7 |
| B | 6 âges retirés (85, 16, 25, 80, 67, 70 ans) ; les durées (« client depuis quinze ans », « prêt sur 25 ans ») restent DATE | lots 2, 3, 4, 6, 7 |
| C, D | règles écrites dans la grille, aucune étiquette modifiée | 01_2 §3 |
| E | 4 codes retirés (RIO, PIN, PUK ×2) ; définition de PRODUIT ajoutée | lots 1, 8 ; 01_2 §3 ; `brouillons/FORMAT.md` |
| F | `split_by_call` stratifié par lot (graine 42) : 16 appels de train, 2 de validation et 2 de test par lot | 01_3 (+ test) ; champ `lot` ajouté à `calls.jsonl` (01_2) |

`calls.jsonl` a été régénéré. Contrôle par rapport à l'ancienne version : **0 étiquette de polarité, d'émotion ou d'intention modifiée**,
30 entités retirées (les 7 erreurs des lots 7 et 8, plus les 23 cas A, B et E), `accueil_ubs.jsonl` identique.
Nouveau découpage : train 128 appels (972 répliques), validation 16 (116), test 16 (126), chaque lot représenté 2 fois en validation et 2 fois en test.

**Prochaine étape (Ivan Junior) :** ~~relancer 03_4, 03_1, 03_2 puis 06_1 avec `RETRAIN = True`~~ → **pas de réentraînement**,
voir « Mise à jour de F » plus bas.

---

## A. Les pourcentages sont-ils des MONTANT ? (13 cas)

- Exemples : `4 %=MONTANT` (lot 2), `3,4 %=MONTANT` (lot 3), `20 %=MONTANT` (lot 4), `50 %=MONTANT` (lot 6), `100 %=MONTANT` (lot 7, c134).
- Problème : la regex `AMOUNT_RE` (03_0) ne reconnaît que les devises (euros, €, EUR, dirhams, DH, MAD). Elle ne trouvera
  **jamais** ces pourcentages, ce qui fait 13 faux négatifs inévitables dans l'évaluation NER (03_3).
- **Proposition (Stevy) :** retirer les pourcentages des entités dans les 8 lots. Une somme d'argent reste MONTANT.
- Décision : **d'accord avec la proposition** (Ivan Junior, 2026-12-28). On retire les pourcentages des entités dans les 8 lots ;
  MONTANT = une somme d'argent avec sa devise. Sans effet sur les modèles de sentiment et d'intention.

## B. Les âges sont-ils des DATE ? (environ 6 cas)

- Exemples : `85 ans=DATE` (lot 2), `16 ans=DATE` (lot 3), `80 ans=DATE` (lot 4), `67 ans=DATE` (lot 6), `70 ans=DATE` (lot 7, c132).
- La grille dit : « les durées et les heures comptent comme DATE ». Elle ne parle pas des âges. Un âge n'est ni un moment ni une durée d'attente.
- Proposition : retirer les âges, ou bien écrire dans la grille que l'âge compte comme DATE.
- Décision : **retirer les âges** (Ivan Junior, 2026-12-28). Un âge n'est ni un moment ni une durée ; la grille reste simple :
  DATE = une date, une heure ou une durée.

## C. Peut-on écrire `0 fru` (polarité neutre et émotion frustration) ? (18 cas)

- Exemples : « ma carte cadeau ne fonctionne pas sur votre site » `0 fru pan` (lot 4) ;
  « la pharmacie refuse ma carte de mutuelle » `0 fru pan` (lot 7, c122).
- Le corpus l'utilise pour une « petite gêne dite calmement ». Pourtant, la grille donne « Ma facture est fausse » = **négatif**.
- Proposition : soit passer ces répliques en `- fru`, soit écrire dans la grille que `0 fru` est permis pour un problème signalé calmement.
- Décision : **garder `0 fru` et l'écrire dans la grille** (Ivan Junior, 2026-12-28) : « un problème signalé **calmement** = polarité `0` ;
  l'émotion `frustration` note la gêne ». La polarité mesure le **ton**, l'émotion le **ressenti** : les deux axes peuvent diverger.
  Raison pratique : changer ces 18 étiquettes oblige à réentraîner la polarité et l'émotion (03_1) et à refaire 06_1 (2 à 3 h de CPU)
  à une semaine de la remise. L'exemple de la grille « Ma facture est fausse » reste négatif quand le client se plaint.

## D. L'agent qui annonce une mauvaise nouvelle est-il négatif ? (22 cas `-`, 97 cas `+`)

- Exemples : « Non, malheureusement, seulement pour les prochains achats. » `- neu` (lot 7, c121) ;
  « Je suis désolé, la garantie est de deux ans, elle est donc expirée. » `- neu` (lot 4).
- La grille dit : la polarité est « l'attitude exprimée par le locuteur, pas le sujet ». Un agent calme qui annonce un refus serait donc plutôt `0`.
  Aujourd'hui, le corpus fait suivre le ton de l'agent à la nouvelle annoncée, dans les deux sens (`-` et `+`).
- Proposition : garder la pratique actuelle et l'écrire dans la grille, ou passer les répliques d'agent en `0` sauf émotion explicite (« Toutes mes félicitations ! »).
- Décision : **garder la pratique actuelle et l'écrire dans la grille** (Ivan Junior, 2026-12-28) : « pour l'agent, la polarité suit le ton
  de ce qu'il annonce : `-` pour un refus ou une mauvaise nouvelle (« malheureusement… »), `+` pour une solution ou une bonne nouvelle ».
  Raisons : 119 répliques concernées (22 `-`, 97 `+`), donc tout le modèle de polarité à réentraîner ; la référence d'Accueil UBS
  (annotée par Claude) suit la même logique pour l'agent (une politesse chaleureuse y est notée `+`). On le signale comme **limite** dans le rapport (écart avec la définition « attitude, pas sujet »).

## E. Un code (PIN, PUK, RIO) est-il un PRODUIT ? (3 cas)

- Exemples : `code PIN=PRODUIT ; code PUK=PRODUIT` (lot 8, c151), `code RIO=PRODUIT` (lot 1).
- La grille ne définit pas PRODUIT. Dans le reste du corpus, PRODUIT désigne ce que l'entreprise vend ou couvre :
  box, carte SIM, lunettes, canapé, livret A. Un code est une information, comme un mot de passe : on ne l'achète pas.
- Proposition : retirer les codes, et définir PRODUIT dans la grille (« bien ou service vendu, loué ou assuré par l'entreprise »).
- Décision : **d'accord avec la proposition** (Ivan Junior, 2026-12-28) : retirer les codes et ajouter la définition de PRODUIT à la grille.

> **Avis de Traoré** sur A à E : _à compléter._

## F. Faut-il stratifier le découpage train / val / test ? (03_1, 03_2, 03_4)

`split_by_call(calls)` (01_3, graine 42, 80 / 10 / 10) mélange les appels au hasard. Sur les 160 appels, cela donne :

| Ensemble | Appels | Répliques | Domaines absents | Cas difficiles (lot 8) |
|---|---|---|---|---|
| Train | 128 | 972 | aucun | 15 |
| Validation | 16 | 120 | aucun | 5 (c147, c151, c153, c154, c159) |
| Test | 16 | 122 | **assurance** | **0** |

- Problème : le test synthétique ne contient ni assurance ni aucun cas difficile (ironie, sarcasme, double négation).
  Son score ne dit donc rien de la gestion de ces pièges, alors que c'est l'un des arguments du projet en faveur de CamemBERT face au TF-IDF.
- Proposition : un découpage **stratifié par lot**, avec 2 appels de chaque lot en validation et 2 en test (16 / 16, le reste en train).
  Le test garde la même taille, mais couvre les 8 lots, dont 2 cas difficiles.
- Coût : les scores déjà obtenus en 03_1, 03_2 et 03_4 changent. Il faut réentraîner une fois, de préférence après les décisions A à E
  et la régénération de `calls.jsonl`, pour ne réentraîner qu'une fois.
- Décision : **d'accord avec le découpage stratifié par lot** (Ivan Junior, 2026-12-28). Sans lui, le test ne mesure pas les pièges
  (ironie, sarcasme, double négation) qui justifient CamemBERT face au TF-IDF.
  Ordre, pour ne réentraîner **qu'une seule fois** :
  1. Stevy applique A, B et E aux 8 lots, met le découpage stratifié dans `split_by_call` (01_3) et régénère `calls.jsonl` (01_2).
     Garder la graine 42, pour que le découpage reste reproductible.
  2. Stevy prévient Ivan Junior, qui relance 03_4, 03_1, 03_2 puis 06_1 avec `RETRAIN = True` (environ 3 h de CPU).
     Les scores actuels sont remplacés ; Accueil UBS (vrais appels) n'est pas touché par ce découpage.
  3. Traoré attend les nouveaux checkpoints avant de brancher le pipeline (05_1).

> **Avis de Traoré** sur F : _à compléter._

**Mise à jour de F (Ivan Junior, 2026-12-28) : on garde les modèles actuels, sans réentraînement.**
Le réentraînement complet prend environ 5 h sur CPU, trop long à ce stade du projet.
- Les modèles de `checkpoints/` (polarité, émotion, intentions, variantes de 06_1) restent ceux entraînés avec l'**ancien découpage**
  (mélange simple, graine 42). Les résultats de 03_1, 03_2, 03_4, 06_1 et 06_2 restent ceux de cet ancien découpage.
- ⚠️ **Ne pas relancer 03_1, 03_2, 06_1 ni 06_2 avec ces checkpoints** : `split_by_call` est maintenant stratifié, et
  **14 des 16 appels du nouveau test étaient dans l'ancien entraînement**. Les scores seraient gonflés (le modèle aurait déjà vu les réponses).
- Les résultats sur **Accueil UBS** (vrais appels) restent **valables** : ces appels n'ont jamais servi à l'entraînement, quel que soit le découpage.
- **Limite à écrire dans le rapport :** le test synthétique (16 appels) ne contient ni appel d'assurance ni cas difficile du lot 8 ;
  les pièges du lot 8 sont évalués à part, sur 5 appels de validation (06_2 § 2.2), ce qui est légèrement optimiste.
- Le découpage stratifié reste dans 01_3 : il servira si l'équipe réentraîne plus tard (par exemple sur Colab, environ 45 min de GPU).
- Traoré peut brancher les checkpoints actuels dans le pipeline (05_1).

---

## Corrections déjà faites (lot 7, erreurs nettes)

| Appel | Avant | Après | Raison |
|---|---|---|---|
| c124 | `100 %=MONTANT` (« panier 100 % santé ») | entité retirée | nom d'un dispositif, pas une somme d'argent |
| c128 | `quatre séances=MONTANT ; 30 euros=MONTANT` | `30 euros=MONTANT` | un nombre de séances n'est pas de l'argent |
| c129 | `genou=PRODUIT ; le 5 mars=DATE` | `le 5 mars=DATE` | partie du corps, pas un produit |
| c131 | `100 %=MONTANT` (« le 100 % santé ») | entité retirée | nom d'un dispositif |

## Corrections déjà faites (lot 8, erreurs nettes)

Les pièges du lot 8 (ironie, sarcasme, double négation, politesse avec colère, mots négatifs sans plainte) sont bien annotés.

| Appel | Avant | Après | Raison |
|---|---|---|---|
| c152 | `12 kVA=PRODUIT ; 6=PRODUIT` | entités retirées | une puissance électrique est une mesure, pas un produit |
| c153 | `rouge=PRODUIT` | entité retirée | une couleur ; le produit est la robe |

## Corrections faites (lots 4 à 6, relecture d'Ivan Junior, 2026-12-28)

60 appels, 465 répliques, 336 entités relus. Aucune erreur de format ; toutes les entités sont des extraits exacts de leur réplique ;
toutes les réponses des questions sont des extraits exacts d'une réplique. **12 corrections**, dont 9 qui appliquent les décisions A et B
aux lots 4 à 6 (aucun cas E dans ces lots) :

| Lot | Appel | Avant | Après | Raison |
|---|---|---|---|---|
| 4 | c074 | `20 %=MONTANT` (« code promo de 20 % ») | entité retirée | décision A |
| 5 | c088 | `15 %=MONTANT` (« augmente de 15 % ») | entité retirée | décision A |
| 5 | c088 | `8 %=MONTANT` (« remise fidélité de 8 % ») | entité retirée | décision A |
| 5 | c096 | `80 %=MONTANT ; 1 500 euros=MONTANT` | `1 500 euros=MONTANT` | décision A |
| 6 | c101 | `50 %=MONTANT` (« remboursé à 50 % ») | entité retirée | décision A |
| 6 | c104 | `50 %=MONTANT` (« 50 % du billet ») | entité retirée | décision A |
| 6 | c110 | `carte Senior=PRODUIT ; 49 euros=MONTANT ; 30 %=MONTANT` | `carte Senior=PRODUIT ; 49 euros=MONTANT` | décision A |
| 4 | c075 | `80 ans=DATE` (« Ma mère a 80 ans ») | entité retirée | décision B (âge) |
| 6 | c110 | `67 ans=DATE` (« j'ai 67 ans ») | entité retirée | décision B (âge) |
| 6 | c116 | `N3=PRODUIT` (« le bus de nuit N3 ») | `N3=LIEU` | harmonisation : les lignes `ligne 2` et `ligne 12` sont en LIEU |
| 6 | c103 | `Paris-Marseille=LIEU` | `Paris=LIEU ; Marseille=LIEU` | un trajet n'est pas un lieu ; chaque ville l'est |
| 4 | c075 | agent « C'est inacceptable. Je fais un signalement… » `0 neu` | `- neu` | décision D : l'agent exprime une indignation, la polarité suit le ton |

**Gardés volontairement :**
- les **durées** en DATE (« un an », « deux ans », « deux ans et trois mois », « depuis douze ans ») : la grille compte les durées comme DATE ;
- les **biens assurés** en PRODUIT, y compris une partie d'un bien (portière, pare-chocs, pare-brise, toiture, clôture, lot 5) :
  c'est ce que l'assurance couvre (définition de E), contrairement au « genou » de c129 ;
- les 10 répliques `0 fru` (décision C) et les 53 répliques d'agent en `+` ou `-` (décision D).

**À écrire dans la grille (proposition) :** l'intention `cmd` couvre aussi une **nouvelle commande ou réservation**
(c103 billets de train, c119 parking, c076 « Je peux la réserver ? ») : « `cmd` = commande, réservation ou suivi de livraison ».

Les 9 corrections A et B ci-dessus avaient aussi été faites par Stevy (étape 1 de F, identiques ligne pour ligne).
Les **3 corrections en plus** (c116 `N3`, c103 `Paris` / `Marseille`, c075 polarité de l'agent) ont été ajoutées ensuite :
`calls.jsonl` a été **régénéré à nouveau** avec 01_2. Contrôle : seules ces 3 répliques changent, **1 étiquette de polarité**
modifiée (c075, agent), 2 répliques aux entités modifiées ; le découpage stratifié est inchangé. Restent les lots 1 à 3, à relire par Traoré.
