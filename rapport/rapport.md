# AlphaAudit : cette anomalie de marché tient-elle encore ?

Projet IA générative · Data&IA · Dr Issam Falih · parcours Texte · Wendy BELINGA et Oumar BA · décembre 2026

## 1. Problème

Des centaines d'articles affirment avoir trouvé une stratégie qui bat le marché, une « anomalie ». Beaucoup ne résistent pas à une nouvelle vérification : McLean et Pontiff (2016) mesurent des rendements plus faibles de 26 % hors échantillon et de 58 % après publication. Un étudiant en finance ou un analyste junior qui pose la question à un LLM seul reçoit une réponse assurée, dont les chiffres sont souvent inventés. AlphaAudit répond à partir de la fiche de l'article et d'un calcul refait sur les rendements réels. La question du projet est : **qu'apportent, en chiffres, le RAG, puis les outils, puis un agent relecteur ?**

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
- **Fidélité** : part des chiffres de la réponse retrouvés, à l'arrondi près, dans les passages, les résultats d'outils ou la question.
