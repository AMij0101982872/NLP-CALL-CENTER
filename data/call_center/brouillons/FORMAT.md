# Format des brouillons d'appels synthétiques

Un fichier `lot_NN_<domaine>.txt` contient plusieurs appels. Le notebook `01_2_jeu_centre_appels`
les lit, les valide et les exporte en `../calls.jsonl` (schéma du § 1 de 01_2).

```
=== c001 | télécom | facture erronée | résolu
A: Réplique de l'agent. || 0 neu
C: Réplique du client. || - fru rec || mars=DATE ; 89 euros=MONTANT
R: Résumé en 1 à 3 phrases.
Q: Question ? => extrait exact d'une réplique
```

- En-tête : `=== identifiant | domaine | scénario | issue` (issue : résolu, non résolu, escaladé, partiel).
- `A:` agent, `C:` client. Après `||` : polarité puis émotion ; pour le client, en plus, l'intention.
- Entités facultatives après le second `||` : `texte exact=TYPE`, séparées par ` ; `.
- `R:` résumé de référence ; `Q:` question => réponse, qui doit être un **extrait exact** d'une réplique.

| Code | Polarité | Code | Émotion | Code | Intention (répliques client) |
|---|---|---|---|---|---|
| `-` | négatif | `col` | colère | `sal` | salutation / politesse |
| `0` | neutre | `fru` | frustration | `ide` | identification |
| `+` | positif | `sat` | satisfaction | `rec` | réclamation |
| | | `inq` | inquiétude | `pan` | panne / problème technique |
| | | `neu` | neutre | `inf` | demande d'information |
| | | | | `mod` | modification de contrat |
| | | | | `res` | résiliation |
| | | | | `rem` | remboursement |
| | | | | `cmd` | suivi de commande / livraison |

Entités : `PER`, `DATE`, `MONTANT`, `PRODUIT`, `LIEU`, `ORG`.
- `DATE` = une date, une heure ou une durée (pas un âge) ; `MONTANT` = une somme d'argent avec sa devise (pas un pourcentage) ;
  `PRODUIT` = un bien ou un service vendu, loué ou assuré par l'entreprise (pas un code, une couleur, une mesure).
- Règles complètes : guide d'annotation de `01_2` (§ 3) et `docs/DECISIONS_ANNOTATION.md`.

**Origine :** brouillons générés avec une IA (Claude), pré-annotés, **à relire et corriger par l'équipe**.
Toutes les entreprises et personnes sont fictives.
