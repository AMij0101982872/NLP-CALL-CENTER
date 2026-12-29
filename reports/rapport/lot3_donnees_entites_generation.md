# Lot 3 — Données, entités nommées et génération

*Rédaction : Stevy. Notebooks : 01_1, 01_2, 01_3, 03_0 (§ entités), 03_3, 04_0, 04_1, 04_2.*

Ce lot fournit à l'équipe le corpus d'appels annoté et son découpage. Il traite aussi les trois tâches qui extraient de l'information d'une conversation : la reconnaissance d'entités nommées, le résumé automatique et les questions-réponses. Pour chaque brique, nous partons d'un modèle pré-entraîné. Nous mesurons ce qu'il vaut sur nos appels, puis nous l'adaptons quand c'est utile, en analysant les erreurs restantes.

## 1. Construction du corpus d'appels

### 1.1 Protocole : entraîner sur du synthétique, tester sur du réel

Il n'existe pas de corpus public d'appels de service client **en français** annoté en sentiment, émotion, intention et entités. L'équipe a donc constitué deux jeux :

| Jeu | Origine | Taille | Rôle |
| --- | --- | --- | --- |
| `calls.jsonl` | **synthétique** : 160 appels rédigés avec une IA (Claude), pré-annotés, puis relus par l'équipe | 1 214 répliques, 8 lots de 20 appels | entraînement, validation, test synthétique |
| `accueil_ubs.jsonl` | **réel** : 38 appels au standard de l'Université de Bretagne Sud (Antoine, 2016) | 339 répliques | test final sur de vrais appels |

Les huit lots couvrent sept domaines (télécom, énergie, banque, e-commerce, assurance, transport, santé). Le huitième lot regroupe des **cas difficiles** : ironie, sarcasme, double négation, politesse mêlée de colère, transcription orale avec hésitations. Chaque appel comporte, pour chaque réplique, la polarité (3 classes), l'émotion (5 classes) et l'intention du client (9 classes). Il comporte aussi les entités (6 types : PER, ORG, LIEU, DATE, MONTANT, PRODUIT), un résumé de référence et deux questions avec leur réponse, qui est un extrait exact du dialogue.

### 1.2 Guide d'annotation et relecture

Le guide (notebook 01_2, § 3) fixe une règle par champ. La **polarité** mesure le ton de la réplique et l'**émotion** le ressenti du locuteur ; les deux axes peuvent diverger. Le guide traite aussi les cas difficiles : l'ironie est négative, la double négation positive, et la politesse n'annule pas la colère.

La relecture des lots 7 et 8 a validé automatiquement le format : codes connus, entités et réponses retrouvées mot pour mot dans le texte. Elle a surtout relevé des **erreurs de sens** dans les entités : un pourcentage noté MONTANT, « quatre séances » noté MONTANT, « genou » ou une couleur notés PRODUIT. Avant de corriger, nous avons vérifié si chaque usage se retrouvait dans les autres lots. Corriger un seul lot aurait appris au modèle deux règles contradictoires.

Six décisions ont été prises en équipe et appliquées aux huit lots (`docs/DECISIONS_ANNOTATION.md`) :

| Point | Décision |
| --- | --- |
| A | Les pourcentages ne sont pas des MONTANT (13 cas retirés). MONTANT = une somme d'argent avec sa devise. |
| B | Les âges ne sont pas des DATE (6 cas retirés). DATE = une date, une heure ou une durée. |
| C | `neutre` + `frustration` est permis : un problème signalé calmement garde une polarité neutre (18 cas, règle écrite dans le guide). |
| D | Pour l'agent, la polarité suit le ton de la nouvelle annoncée (119 cas, règle écrite dans le guide, signalée comme limite). |
| E | Un code (PIN, PUK, RIO) n'est pas un PRODUIT (4 cas retirés). PRODUIT = un bien ou un service vendu, loué ou assuré par l'entreprise. |
| F | Le découpage train / validation / test est stratifié par lot (§ 1.3). |

C et D n'ont pas été corrigés dans les données : cela aurait modifié 137 étiquettes de polarité et imposé de réentraîner tous les modèles de sentiment à une semaine de la remise. Nous avons préféré écrire la règle dans le guide, pour qu'elle soit appliquée de façon cohérente, et la présenter comme une limite. La régénération de `calls.jsonl` a été contrôlée : aucune étiquette de polarité, d'émotion ou d'intention n'a changé, 30 entités ont été retirées et `accueil_ubs.jsonl` est resté identique.

### 1.3 Découpage par appel, stratifié par lot

Les répliques d'un même appel partagent le client, le produit, les noms et les montants. Les répartir entre l'entraînement et le test créerait une **fuite de données** qui gonflerait les scores. Le découpage se fait donc **par appel** (`split_by_call`, 01_3), avec une graine fixe (42) pour que toute l'équipe obtienne le même.

Un premier découpage purement aléatoire laissait le test sans aucun appel d'assurance et sans aucun des 20 cas difficiles. Le score n'aurait alors rien mesuré de la gestion de l'ironie, qui justifie pourtant l'usage de CamemBERT face au TF-IDF. Le découpage est désormais **stratifié par lot** :

| Ensemble | Appels | Répliques | Composition |
| --- | --- | --- | --- |
| Entraînement | 128 | 972 | 16 appels par lot |
| Validation | 16 | 116 | 2 appels par lot |
| Test | 16 | 126 | 2 appels par lot, dont 2 cas difficiles |

## 2. Corpus publics et décalage de domaine

Le notebook 01_1 décrit les corpus publics disponibles pour les tâches du projet (figure 1). Ils sont volumineux, mais **très éloignés de nos appels** :

| Corpus | Tâche | Exemples | Mots par texte (médiane) | Écart avec nos appels |
| --- | --- | --- | --- | --- |
| Allociné (Blard, 2020) | polarité | 200 000 | 66 | 2 classes seulement : **aucun exemple neutre**, alors que 38 % de nos répliques client le sont |
| MASSIVE fr-FR (FitzGerald et al., 2022) | intentions | 16 521 | 7 | 60 intentions d'assistant vocal (alarme, musique, météo), très déséquilibrées (4 à 810 exemples) |
| WikiNER (Nothman et al., 2013) | entités | 134 092 | 23 | ni DATE, ni MONTANT, ni PRODUIT |
| OrangeSum (Kamal Eddine et al., 2021) | résumé | 24 401 | 313 (résumé : 32) | articles de presse, pas des dialogues |
| **Nos appels** | toutes | 1 214 | **10** | — |

![Figure 1 — Corpus publics et décalage de domaine](figures/01_1_corpus_publics.png)

*Figure 1 — Longueur des textes, distribution de la polarité, entités de WikiNER et intentions de MASSIVE.*

Ce **décalage de domaine** justifie le fine-tuning sur nos propres appels. Un classifieur entraîné sur Allociné, par exemple, ne peut jamais prédire « neutre ». Les corpus publics servent de point de comparaison ou d'étape intermédiaire. Côté technique, MASSIVE et OrangeSum reposent sur des scripts de chargement que la bibliothèque `datasets` refuse depuis sa version 4. Nous les lisons désormais via leur conversion Parquet officielle.

## 3. Reconnaissance d'entités nommées

### 3.1 Méthode et mesure

La reconnaissance d'entités est une tâche d'**étiquetage de jetons**. Le modèle de départ, `camembert-ner-with-dates`, est un CamemBERT (Martin et al., 2020) entraîné sur WikiNER et enrichi des dates. Il reconnaît PER, ORG, LOC, DATE et MISC. Les montants sont détectés par une expression régulière (un nombre suivi d'une devise).

Nous mesurons la précision, le rappel et le F1 au niveau des entités, de deux façons :
- **strict** : même type et mêmes bornes ;
- **chevauchement** : même type et passages qui se recouvrent.

L'écart entre les deux mesure les erreurs de bornes. Le modèle pré-entraîné n'a jamais vu nos appels : nous l'évaluons sur les 160 appels (847 entités).

### 3.2 Modèle pré-entraîné

Le F1 strict global atteint **0,72** (0,82 en chevauchement). Le modèle est bon sur MONTANT (0,93, grâce à l'expression régulière) et sur PER (0,89), et moyen sur ORG (0,72) et LIEU (0,62). Sur DATE, il obtient 0,63 en strict mais 0,86 en chevauchement : ce sont surtout des erreurs de bornes. Il est nul sur PRODUIT, un type qu'il ne connaît pas.

L'analyse des 327 erreurs donne :
- 192 oublis, dont 84 PRODUIT et 39 ORG (par exemple « Énergis ») ;
- 78 erreurs de bornes, dont 54 sur DATE ;
- 29 fausses alarmes (« maintenant » pris pour une date) ;
- 28 erreurs de type.

L'expression régulière manque aussi les montants énoncés sans devise (« au lieu de 45 »).

### 3.3 Fine-tuning

Le modèle est fine-tuné sur les répliques des 128 appels d'entraînement. La meilleure époque est choisie sur le F1 macro des entités en validation. Trois choix ont été nécessaires, chacun motivé par un essai qui avait échoué :

1. **Réutiliser la tête de classification pré-entraînée.** Une tête neuve, initialisée au hasard, donnait des scores de confiance de 0,1 à 0,45, sous le seuil de 0,6 : aucune entité n'était retenue. Nous gardons donc le schéma IO du modèle et initialisons nos étiquettes à partir des siennes : LIEU ← LOC, PRODUIT ← MISC, MONTANT ← DATE. C'est le principe du **transfert d'apprentissage**.
2. **Pondérer la perte.** Avec 11 826 jetons `O` contre 158 jetons PRODUIT, le modèle apprenait à ignorer PRODUIT. La perte est donc pondérée par √(N / (K · n_c)).
3. **Ne pas faire partir deux nouvelles étiquettes de la même ligne.** Initialisés tous deux depuis MISC, PRODUIT et MONTANT se partageaient la confiance (environ 0,5 chacun). Initialiser MONTANT depuis DATE porte la confiance sur les produits à 0,97–0,99.

L'entraînement dure environ une minute sur un GPU T4. Les résultats sur le test (16 appels, 87 entités) figurent dans le tableau et la figure 2 :

| Type | Pré-entraîné | Fine-tuné |
| --- | --- | --- |
| PER | 0,97 | 1,00 |
| ORG | 0,72 | 1,00 |
| LIEU | 0,67 | 0,60 |
| DATE | 0,56 | 0,88 |
| MONTANT | 0,92 | 0,92 |
| PRODUIT | 0,00 | 0,70 |
| **Total (F1 strict)** | **0,70** | **0,89** |

![Figure 2 — F1 strict par type d'entité](figures/03_3_f1_entites.png)

*Figure 2 — F1 strict par type d'entité sur le test, avant et après fine-tuning.*

Le modèle a appris nos conventions (organisations du corpus, bornes des dates) et un nouveau type, PRODUIT. Deux limites tempèrent ce résultat :
- **Taille du test.** Il ne compte que 11 produits et 6 lieux : un exemple de plus ou de moins déplace le F1 d'environ 9 points.
- **Cas ambigus.** Les parkings « P1 » et « P3 », notés LIEU dans la référence, sont prédits PRODUIT. C'est la seule source de fausses alarmes PRODUIT et une partie de la baisse sur LIEU.

## 4. Résumé automatique

### 4.1 Modèle et mesure

Le résumé est **abstractif** : le modèle réécrit au lieu de recopier. Il utilise BARThez (Kamal Eddine et al., 2021), un modèle encodeur-décodeur de type BART (Lewis et al., 2020) pré-entraîné sur du français, puis fine-tuné sur OrangeSum. Le décodage se fait par recherche en faisceau.

La qualité est mesurée par ROUGE-1, ROUGE-2 et ROUGE-L (Lin, 2004), en F1. Le découpage en mots par défaut de la bibliothèque `rouge_score` ne conserve que les lettres a-z : « réclamation » y devient « r » + « clamation ». Nous l'avons remplacé par un découpage qui conserve les caractères accentués. Comme ROUGE ne mesure pas la fidélité, nous comptons aussi les **chiffres inventés** : un nombre du résumé absent de la conversation.

### 4.2 Résultats

| Expérience | ROUGE-1 | ROUGE-2 | ROUGE-L | Remarque |
| --- | --- | --- | --- | --- |
| OrangeSum, 200 articles du test | 0,30 | 0,12 | 0,23 | publié : 0,31 / 0,13 / 0,22, ce qui valide notre évaluation |
| Nos 160 appels, BARThez OrangeSum | 0,27 | 0,13 | 0,22 | résumés de 15 mots contre 33 en référence |
| Test, BARThez OrangeSum | 0,26 | 0,12 | 0,21 | 16 mots |
| Test, **BARThez fine-tuné** | **0,53** | **0,34** | **0,43** | 26 mots (référence : 34) |

Sans adaptation, BARThez reproduit le style « une phrase » des articles de presse. Il lui arrive aussi de recopier une réplique telle quelle. Le fine-tuning sur les 128 appels d'entraînement (environ une minute sur GPU) **double** les scores ROUGE (figure 3) : le modèle a appris la forme de nos résumés. Aucun chiffre inventé n'apparaît sur le test, ni avant ni après ; avant fine-tuning, 3 % des résumés sur les 160 appels en contenaient un.

La recherche en faisceau améliore légèrement les scores pour un coût faible. Le ROUGE-L passe de 0,211 en décodage glouton à 0,223 avec 4 faisceaux et 0,234 avec 8, pour 0,16 puis 0,20 puis 0,23 seconde par appel.

![Figure 3 — ROUGE du résumé](figures/04_1_rouge_resume.png)

*Figure 3 — ROUGE sur OrangeSum, sur nos appels, puis après fine-tuning (test).*

### 4.3 Analyse qualitative

La relecture des résumés révèle des erreurs que ROUGE ne pénalise presque pas, puisque les bons mots sont présents :
- une **hallucination d'entité** : « EDF » cité pour un fournisseur fictif, avant fine-tuning ;
- des **rôles inversés** : « Le client retire ces frais », alors que c'est l'agente ;
- un **discours direct mal transposé** : « …si vous restez » ;
- une **phrase incohérente** : « son téléphone a changé de téléphone ».

L'indicateur de chiffres inventés ne détecte pas la première erreur, qui ne porte pas sur un nombre. La fidélité des résumés reste donc à vérifier par une relecture humaine ou par un contrôle des entités (§ 6).

## 5. Questions-réponses

### 5.1 Méthode et mesure

Le chatbot est **extractif**. Pour chaque jeton de la conversation, le modèle `camembert-base-squadFR-fquad-piaf`, entraîné sur FQuAD (d'Hoffschmidt et al., 2020) et PIAF (Keraron et al., 2020), prédit un score de début et un score de fin de réponse. Il renvoie ensuite le segment qui maximise leur somme. Les conversations plus longues que la fenêtre du modèle (384 jetons) sont découpées en fenêtres qui se chevauchent ; nos appels, d'environ 200 jetons, tiennent dans une seule.

Nous mesurons l'**Exact Match** (EM) et le **F1** sur les mots, après la normalisation habituelle de SQuAD (Rajpurkar et al., 2016) adaptée au français : minuscules, ponctuation et articles retirés. Le modèle n'a pas été fine-tuné : il est évalué sur les 320 questions des 160 appels.

### 5.2 Résultats

| Évaluation | Exact Match | F1 |
| --- | --- | --- |
| 160 appels (320 questions) | **0,70** | **0,88** |
| Test (16 appels, 32 questions) | 0,88 | 0,97 |

Bien qu'entraîné sur des questions portant sur Wikipédia, le modèle localise la bonne réponse dans la grande majorité des cas (figure 4). Les résultats varient selon le type de question et le lot :
- **Questions courtes et factuelles.** Il est très bon sur « quand » (EM 0,91) et « quel » (0,85).
- **Questions à préposition.** « Dans quel pays… » tombe à 0,51 en EM, mais reste à 0,84 en F1. Le modèle répond « Canada » quand la référence porte « au Canada » : la réponse est correcte, mais l'Exact Match la rejette.
- **Lots.** Le lot des cas difficiles est le plus dur (EM 0,50).

Sur 320 réponses, 225 sont exactes et 85 partielles (un mot en trop ou en moins). Seules 10 sont fausses : le modèle y désigne un passage voisin, par exemple « 50 % » au lieu de « 43 euros ».

![Figure 4 — Exact Match et F1 par type de question](figures/04_2_qr_par_type.png)

*Figure 4 — Exact Match et F1 du chatbot par type de question (160 appels).*

### 5.3 Répondre ou s'abstenir

Un modèle extractif **renvoie toujours un passage**, même quand la réponse est absente de l'appel. Interrogé sur un « numéro de commande » qui n'existe pas, il renvoie le numéro client. Le score de confiance offre un garde-fou partiel. Il est en moyenne de 15,0 pour les réponses exactes et de 11,1 pour les fausses. En s'abstenant sur les 10 % de réponses les moins sûres, l'EM des réponses données passe de 0,70 à 0,74 ; en s'abstenant sur la moitié, il atteint 0,83. Le modèle peut toutefois se tromper avec assurance (« 50 % » avec un score de 16,1). Le choix du seuil relève d'un arbitrage métier entre couverture et fiabilité.

## 6. Limites et perspectives

| Limite | Conséquence | Piste |
| --- | --- | --- |
| Données d'entraînement synthétiques, rédigées par une IA | appels plus propres et plus typiques que la réalité | test sur de vrais appels (Accueil UBS), ajout d'appels enregistrés |
| Étiquettes du test Accueil UBS produites par la même IA | le score mesure en partie l'accord avec cette IA | κ de Cohen (Cohen, 1960) entre l'IA et un annotateur humain sur une partie des répliques (en cours) |
| Test synthétique de 16 appels | scores sensibles à quelques exemples | intervalles de confiance, ou validation croisée par lot |
| PRODUIT : catégorie floue, 70 exemples d'entraînement | type d'entité le plus faible (F1 0,70) | davantage d'exemples, définition plus précise |
| ROUGE ne mesure pas la fidélité | erreurs de sens non détectées (rôles inversés, entité inventée) | contrôler les entités du résumé avec `extract_entities`, BERTScore, relecture humaine |
| Le chatbot ne sait pas s'abstenir | réponses erronées données avec assurance | seuil de confiance ; fine-tuning avec des questions sans réponse, comme SQuAD 2.0 (Rajpurkar et al., 2018) |
| Modèles fine-tunés non versionnés (environ 500 Mo chacun) | à régénérer pour le pipeline | une minute sur GPU par modèle (sections 2 de 03_3 et 4 de 04_1) |

Le fil conducteur de ce lot est le **transfert d'apprentissage**. Pour les entités comme pour le résumé, un modèle pré-entraîné adapté avec quelques minutes de calcul sur nos 128 appels d'entraînement dépasse nettement le modèle d'origine : le F1 des entités passe de 0,70 à 0,89 et le ROUGE-1 du résumé de 0,26 à 0,53. Le chatbot, lui, atteint un F1 de 0,88 sans adaptation. Les principales difficultés restantes ne se lisent pas dans les scores : la fidélité des sorties génératives et la capacité à repérer à l'avance une réponse erronée. Elles appellent une vérification complémentaire, automatique (cohérence des entités) et humaine.

## Références

- Antoine, J.-Y. (2016). *Accueil_UBS* [corpus]. ORTOLANG, https://hdl.handle.net/11403/sldr000890/v1.
- Blard, T. (2020). *French sentiment analysis with BERT* (jeu de données Allociné). https://github.com/TheophileBlard/french-sentiment-analysis-with-bert.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. *Educational and Psychological Measurement*, 20(1), 37-46.
- d'Hoffschmidt, M., Belblidia, W., Brendlé, T., Heinrich, Q., Vidal, M. (2020). FQuAD: French Question Answering Dataset. *Findings of EMNLP 2020*.
- FitzGerald, J. et al. (2022). MASSIVE: A 1M-Example Multilingual Natural Language Understanding Dataset with 51 Typologically-Diverse Languages. arXiv:2204.08582.
- Kamal Eddine, M., Tixier, A., Vazirgiannis, M. (2021). BARThez: a Skilled Pretrained French Sequence-to-Sequence Model. *EMNLP 2021*.
- Keraron, R., Lancrenon, G., Bras, M., Allary, F., Moyse, G., Scialom, T., Soriano-Morales, E.-P., Staiano, J. (2020). Project PIAF: Building a Native French Question-Answering Dataset. *LREC 2020*.
- Lewis, M. et al. (2020). BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension. *ACL 2020*.
- Lin, C.-Y. (2004). ROUGE: A Package for Automatic Evaluation of Summaries. *Text Summarization Branches Out (ACL Workshop)*.
- Martin, L., Muller, B., Ortiz Suárez, P. J., Dupont, Y., Romary, L., de la Clergerie, É., Seddah, D., Sagot, B. (2020). CamemBERT: a Tasty French Language Model. *ACL 2020*.
- Nothman, J., Ringland, N., Radford, W., Murphy, T., Curran, J. R. (2013). Learning multilingual named entity recognition from Wikipedia. *Artificial Intelligence*, 194, 151-175.
- Rajpurkar, P., Zhang, J., Lopyrev, K., Liang, P. (2016). SQuAD: 100,000+ Questions for Machine Comprehension of Text. *EMNLP 2016*.
- Rajpurkar, P., Jia, R., Liang, P. (2018). Know What You Don't Know: Unanswerable Questions for SQuAD. *ACL 2018*.
- Modèles Hugging Face : `Jean-Baptiste/camembert-ner-with-dates`, `moussaKam/barthez-orangesum-abstract`, `AgentPublic/camembert-base-squadFR-fquad-piaf`.
