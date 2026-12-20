# AlphaAudit : cette anomalie de marché tient-elle encore ?

Projet IA générative · Data&IA · Dr Issam Falih · parcours Texte · Wendy BELINGA et Oumar BA · décembre 2026<br>
Code : [github.com/bel-wendy/alphaaudit-quant-research-agent](https://github.com/bel-wendy/alphaaudit-quant-research-agent)

## 1. Problème

Des centaines d'articles affirment avoir trouvé une stratégie qui bat le marché, une « anomalie ». Beaucoup ne résistent pas à une nouvelle vérification : McLean et Pontiff (2016) mesurent des rendements plus faibles de 26 % hors échantillon et de 58 % après publication. Un étudiant en finance ou un analyste junior qui pose la question à un LLM seul n'obtient aucun chiffre vérifiable : le modèle n'a ni l'article, ni les rendements. AlphaAudit répond à partir de la fiche de l'article et d'un calcul refait sur les rendements réels. La question du projet est : **qu'apportent, en chiffres, le RAG, puis les outils, puis un agent relecteur ?**

## 2. Système

Le même LLM (Qwen2.5 7B, en local avec Ollama, sans GPU) et le même prompt système servent aux quatre niveaux.

| Niveau | Ce qui s'ajoute |
|---|---|
| 0 · LLM seul | Rien : la question et le prompt système. |
| 1 · RAG | 431 passages (fiche et définition de 212 signaux, 7 notes de méthode). Recherche hybride : BM25 et embeddings multilingues fusionnés par RRF. Les 5 premiers passages sont numérotés et cités. |
| 2 · Agent outillé | 5 outils : recherche du niveau 1, statistiques d'un signal, avant/après publication, tests multiples (Holm), registre de conclusions. L'écriture dans le registre demande une confirmation, imposée par le code et non par le prompt. |
| 3 · Multi-agents | Un relecteur sceptique compare la réponse aux preuves. S'il trouve un problème, l'agent révise une seule fois. |

**Écrit sans framework :** BM25, fusion RRF, boucle d'agent, correction de Holm et métrique de fidélité.

**Données.** Documentation des signaux d'Open Source Asset Pricing (Chen et Zimmermann, 2022 ; GitHub, GPL-2.0) et rendements mensuels des 212 portefeuilles long-short de 1926 à 2025 (Hugging Face, release 2026.10, CC BY 4.0). Les notes de méthode sont rédigées par l'équipe. Aucune donnée personnelle.

**Choix de conception.**

- *Recherche hybride plutôt que dense seule* : les questions citent souvent un acronyme exact (Mom12m, NOA), que BM25 repère bien ; les embeddings prennent le relais quand la question est une paraphrase française d'une fiche anglaise.
- *Modèle local plutôt qu'API* : gratuit, reproductible et sans GPU, au prix de la vitesse et d'une moins bonne maîtrise des outils.
- *Contexte porté à 8 192 tokens* : Ollama tronque sinon à 4 096 sans prévenir, et l'agent perd le début de la conversation.

## 3. Protocole

- **Jeu de test** : 40 cas écrits le 5 décembre, avant tout essai du niveau 1, et jamais modifiés (20 réponses dans les documents, 10 multi-étapes, 5 sans réponse, 5 ambigus).
- **Vérité terrain** : les réponses chiffrées attendues sont recalculées par `eval.py` à partir des rendements. Une réponse est juste si la ligne « Réponse finale » contient la valeur à ±5 %.
- **Essais** : 1 essai aux niveaux 0 et 1, 3 essais aux niveaux 2 et 3 (graines 42, 43, 44, température 0,2). Chaque essai est une ligne de `results.csv`, avec sa graine et sa date.
- **Un changement à la fois** : les trois variantes du niveau 1 ne diffèrent que par la recherche.
- **Confirmation** : elle est toujours refusée pendant l'évaluation ; le cas M10 vérifie qu'elle a été demandée.
- **Recall@5** : mesuré par document (un signal ou une note), pas par passage ; chaque signal a deux passages, et en retrouver un suffit.
- **Fidélité** : part des chiffres de la réponse retrouvés, à l'arrondi près, dans les passages, les résultats d'outils ou la question.

## 4. Résultats

- **Le RAG est le seul gain net** : l'exactitude passe de {{N0.exactitude}} à {{N1.exactitude}}. Le niveau 0 n'invente presque rien, car le prompt l'autorise à s'abstenir : il refuse ou demande une précision.
- **Les outils ouvrent les questions de calcul, mais coûtent l'abstention.** Les cas multi-étapes passent de {{N1.exactitude_multi}} à {{N2.exactitude_multi}}, et l'abstention correcte tombe de {{N1.abstention_correcte}} à {{N2.abstention_correcte}}. Au total, l'exactitude reste à {{N2.exactitude}}.
- **La recherche n'est pas le point faible** : le Recall@5 est de {{N1.recall_at_5}}. BM25 seul fait au moins aussi bien que l'hybride en exactitude ; l'écart n'est pas significatif et nous gardons l'hybride, choisi avant de mesurer.
- **Les citations manquent plus qu'elles ne sont fausses.** {{N1.sans_citation}} des réponses du niveau 1 et {{N2.sans_citation}} de celles du niveau 2 ne citent rien ; ce sont surtout des abstentions et des demandes de précision ({{N1.sans_citation_refus}} et {{N2.sans_citation_refus}} d'entre elles). Parmi les réponses qui citent, {{N1.citations_correctes_si_citees}} puis {{N2.citations_correctes_si_citees}} renvoient à un document attendu.

{{results_table}}

*Colonnes « N1 » et « N2 » : versions principales, avec recherche hybride. « N2 controle » : variante ajoutée après coup (voir plus bas).*

{{case_by_case}}

*Un cas est réussi s'il l'est à au moins la moitié des essais. p : probabilité d'un écart au moins aussi grand si les deux systèmes se valaient.*

- **Le relecteur n'apporte rien** : exactitude de {{N3.exactitude}} et pass^3 de {{N3.pass_hat_3}} (contre {{N2.pass_hat_3}}), pour deux fois plus de tokens. Il critique souvent des réponses justes :

{{relecteur}}

**Variante « controle » du niveau 2.** Les erreurs du niveau 2 ont une cause dominante : des demandes de précision inutiles. Nous avons donc ajouté un seul mécanisme : quand l'agent demande une précision, un appel séparé, qui ne voit pas sa réponse, classe la question (claire, sans réponse possible, vague). Dans les deux premiers cas, l'agent recommence une fois avec cette décision. L'exactitude passe de {{N2.exactitude}} à {{N2-controle.exactitude}}, les réponses chiffrées justes de {{N2.exactitude_chiffree}} à {{N2-controle.exactitude_chiffree}} et l'abstention correcte de {{N2.abstention_correcte}} à {{N2-controle.abstention_correcte}}, pour une latence presque égale. **Ce résultat est exploratoire** : l'idée vient des erreurs vues sur ces mêmes 40 cas, donc le score est sans doute optimiste, et l'écart n'est pas significatif au seuil de 5 %. Le niveau 2 d'origine reste notre résultat officiel ; ses trois objectifs ne sont pas atteints, et la variante ne les atteint pas non plus.

{{objectifs}}

## 5. Analyse d'erreurs

Erreurs commentées à l'essai 0. La réponse complète de chaque cas faux est dans `results/errors_level0.md` à `errors_level3.md`.

{{erreurs}}

**La cause commune** est la règle « PRÉCISION » du prompt : un modèle de 7 milliards de paramètres l'applique beaucoup trop souvent. Nous n'avons pas modifié ce prompt, pour ne pas l'ajuster au jeu de test. Même dans la variante, l'agent redemande parfois une précision après avoir appris que la question est claire (D13, M06).

## 6. Limites

- **Peu de cas** : avec 40 cas, seuls de grands écarts sont significatifs ; les groupes de 5 cas ne donnent qu'un ordre de grandeur.
- **Un seul petit modèle**, sans GPU : un modèle plus grand profiterait sans doute mieux des outils et du relecteur.
- **Notation automatique stricte** : une bonne réponse précédée de « PRÉCISION » est comptée fausse.
- **Notation corrigée en cours de route** : quand une réponse contient « PRÉCISION » et « JE NE SAIS PAS », le premier décide. Cette règle date du 18 décembre, après lecture de quelques réponses ; toutes ont été renotées avec elle, et 3 notes du niveau 0 ont changé.
- **Fidélité ≠ justesse** : elle vérifie que les chiffres viennent des preuves, pas qu'ils répondent à la question.
- **Variante perfectible** : comme l'agent recommence, il peut redemander une confirmation déjà refusée (M10). Rien n'est écrit sans accord.

**Conclusion.** Sur ce jeu de test, le RAG apporte le gain le plus net. Les outils rendent possibles les calculs, mais il faut apprendre à l'agent quand répondre, s'abstenir ou demander. Prochaine étape : tester la variante sur de nouveaux cas, puis avec un modèle plus grand.

## 7. Usage des assistants IA

De notre côté, nous avons choisi le thème, posé une première structure du code et de l'arborescence avec les conseils de Claude (version web), fait quelques essais et cherché à régler des problèmes de tokens. Nous avons aussi validé l'ajout de la variante, relu le rapport et enregistré la vidéo.

Nous avons ensuite travaillé avec Claude Code (Anthropic), qui a écrit une grande partie du code et des textes. Son aide a surtout compté sur les points les plus difficiles : la boucle d'agent et la confirmation avant écriture (`agent.py`, `tools.py`), la recherche hybride BM25 et RRF (`bm25.py`, `retrieval.py`), les statistiques et la correction de Holm (`finance.py`), la notation automatique et pass^3 (`grading.py`, `eval.py`), et la variante du niveau 2 (`pipeline.py`). Il a aussi servi pour les tests, le jeu de test, l'analyse des erreurs et la rédaction de ce rapport. Les mesures viennent de Qwen2.5 7B, en local, et tous les chiffres de résultat sont recalculés par `eval.py`.

**Références.** Chen et Zimmermann (2022), *Critical Finance Review* 11(2). McLean et Pontiff (2016), *Journal of Finance* 71(1).
