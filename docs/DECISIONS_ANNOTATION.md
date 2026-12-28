# Décisions d'annotation à trancher (brouillons synthétiques)

Relecture des lots 7 (santé) et 8 (cas difficiles) par Stevy, le 2026-12-28. Pendant cette relecture, 5 choix d'annotation sont apparus.
Ils reviennent **dans les 8 lots** et la grille (01_2 §3) ne les tranche pas, ou les tranche autrement.
Corriger un seul lot rendrait le corpus incohérent. Il faut donc **décider ensemble**, appliquer la règle aux 8 lots
d'un coup, puis l'écrire dans la grille.

**À faire :** Ivan Junior et Traoré, répondez dans la pull request ou complétez la ligne « Décision » de chaque point (A à E).

---

## A. Les pourcentages sont-ils des MONTANT ? (13 cas)

- Exemples : `4 %=MONTANT` (lot 2), `3,4 %=MONTANT` (lot 3), `20 %=MONTANT` (lot 4), `50 %=MONTANT` (lot 6), `100 %=MONTANT` (lot 7, c134).
- Problème : la regex `AMOUNT_RE` (03_0) ne reconnaît que les devises (euros, €, EUR, dirhams, DH, MAD). Elle ne trouvera
  **jamais** ces pourcentages, ce qui fait 13 faux négatifs inévitables dans l'évaluation NER (03_3).
- **Proposition (Stevy) :** retirer les pourcentages des entités dans les 8 lots. Une somme d'argent reste MONTANT.
- Décision :

## B. Les âges sont-ils des DATE ? (environ 6 cas)

- Exemples : `85 ans=DATE` (lot 2), `16 ans=DATE` (lot 3), `80 ans=DATE` (lot 4), `67 ans=DATE` (lot 6), `70 ans=DATE` (lot 7, c132).
- La grille dit : « les durées et les heures comptent comme DATE ». Elle ne parle pas des âges. Un âge n'est ni un moment ni une durée d'attente.
- Proposition : retirer les âges, ou bien écrire dans la grille que l'âge compte comme DATE.
- Décision :

## C. Peut-on écrire `0 fru` (polarité neutre et émotion frustration) ? (18 cas)

- Exemples : « ma carte cadeau ne fonctionne pas sur votre site » `0 fru pan` (lot 4) ;
  « la pharmacie refuse ma carte de mutuelle » `0 fru pan` (lot 7, c122).
- Le corpus l'utilise pour une « petite gêne dite calmement ». Pourtant, la grille donne « Ma facture est fausse » = **négatif**.
- Proposition : soit passer ces répliques en `- fru`, soit écrire dans la grille que `0 fru` est permis pour un problème signalé calmement.
- Décision :

## D. L'agent qui annonce une mauvaise nouvelle est-il négatif ? (22 cas `-`, 97 cas `+`)

- Exemples : « Non, malheureusement, seulement pour les prochains achats. » `- neu` (lot 7, c121) ;
  « Je suis désolé, la garantie est de deux ans, elle est donc expirée. » `- neu` (lot 4).
- La grille dit : la polarité est « l'attitude exprimée par le locuteur, pas le sujet ». Un agent calme qui annonce un refus serait donc plutôt `0`.
  Aujourd'hui, le corpus fait suivre le ton de l'agent à la nouvelle annoncée, dans les deux sens (`-` et `+`).
- Proposition : garder la pratique actuelle et l'écrire dans la grille, ou passer les répliques d'agent en `0` sauf émotion explicite (« Toutes mes félicitations ! »).
- Décision :

## E. Un code (PIN, PUK, RIO) est-il un PRODUIT ? (3 cas)

- Exemples : `code PIN=PRODUIT ; code PUK=PRODUIT` (lot 8, c151), `code RIO=PRODUIT` (lot 1).
- La grille ne définit pas PRODUIT. Dans le reste du corpus, PRODUIT désigne ce que l'entreprise vend ou couvre :
  box, carte SIM, lunettes, canapé, livret A. Un code est une information, comme un mot de passe : on ne l'achète pas.
- Proposition : retirer les codes, et définir PRODUIT dans la grille (« bien ou service vendu, loué ou assuré par l'entreprise »).
- Décision :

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

`calls.jsonl` n'est pas encore régénéré. Il le sera en réexécutant 01_2 une fois les décisions A à D appliquées.
