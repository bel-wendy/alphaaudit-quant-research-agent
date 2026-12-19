# AlphaAudit

Un agent de recherche quantitative qui vérifie si une anomalie de marché publiée tient encore.
Projet du cours IA générative (Data&IA, Dr Issam Falih), parcours Texte.

**Le problème.** Beaucoup de stratégies boursières publiées cessent de fonctionner ensuite. AlphaAudit retrouve
l'article, refait le calcul sur les rendements réels, et dit « je ne sais pas » quand les données manquent.

**Les résultats** (40 cas de test, Qwen2.5 7B en local, sans GPU) :

<!-- RESULTATS -->
| | LLM seul | RAG | Agent | Agent, variante | Relecteur |
|---|---|---|---|---|---|
| Exactitude | 22 % | 45 % | 45 % | 57 % | 43 % |
| Questions de calcul, multi-étapes | 0 % | 0 % | 40 % | 53 % | 37 % |
| Abstention correcte | 80 % | 80 % | 0 % | 60 % | 20 % |
| Secondes par question | 10 | 21 | 36 | 37 | 82 |
<!-- /RESULTATS -->

Le RAG apporte le gain le plus net. Les outils permettent les calculs, mais l'agent ne sait plus s'abstenir ; la variante
« controle » corrige une partie de ce défaut (résultat exploratoire, p = 0,07). Le relecteur n'apporte rien.
Détails : [rapport/rapport.pdf](rapport/rapport.pdf).

**Essayer en une commande** (après l'installation) :
`python run.py --level 2 "Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?"`

## Les quatre niveaux

Le même LLM est mesuré à quatre niveaux, avec le même protocole :

| Niveau | Ce qui change | Fichier |
|---|---|---|
| 0 · LLM seul | rien : le même prompt système, sans documents ni outils | `alphaaudit/pipeline.py` |
| 1 · RAG | recherche hybride BM25 + embeddings fusionnés par RRF, passages numérotés, citations, droit de dire « je ne sais pas » | `bm25.py`, `retrieval.py` |
| 2 · Agent outillé | 5 outils (recherche, statistiques, avant/après publication, tests multiples, registre avec confirmation) | `tools.py`, `agent.py` |
| 3 · Extension | multi-agents : un relecteur sceptique vérifie chaque chiffre, puis l'agent révise une fois | `pipeline.py` (`_review`) |

Composants écrits sans framework : BM25 (`bm25.py`), fusion RRF (`retrieval.py`), boucle d'agent (`agent.py`),
correction de Holm (`finance.py`) et métrique de fidélité chiffrée (`grading.py`).

## Installation (sans GPU)

Python 3.13, 8 Go de RAM libres conseillés, environ 10 Go de disque.

```powershell
python -m venv .venv
.venv\Scripts\activate                  # Linux / macOS : source .venv/bin/activate
pip install -r requirements.txt
```

### LLM local gratuit (Ollama)

1. Installer Ollama : https://ollama.com
2. `ollama pull qwen2.5:7b` (4,7 Go)
3. `ollama create alphaaudit-qwen2.5-7b -f Modelfile`

L'étape 3 porte le contexte à 8 192 tokens. Sans elle, Ollama tronque à 4 096 tokens sans prévenir.
Pour un run long, lancer le serveur avec `ollama serve` plutôt qu'avec l'application : celle-ci peut se mettre à
jour toute seule et couper le run. Un run coupé se reprend avec `python eval.py --levels 2 3 --resume <run_id>`.

Pour une API payante compatible OpenAI, définir `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`, et
`PRICE_IN_PER_1K` / `PRICE_OUT_PER_1K` pour que le coût soit mesuré.

### Données

```bash
python scripts/download_data.py          # rendements long-short -> data/returns_ls.csv
```

Le script télécharge la release 2026.10 d'Open Source Asset Pricing depuis Hugging Face (fichier `PredictorPortsFull.parquet`, jambe long-short).
En cas de problème, téléchargez à la main le fichier des rendements des portefeuilles sur
https://www.openassetpricing.com puis lancez `python scripts/download_data.py --from-csv <fichier>`.

`data/SignalDoc.csv` (documentation des 331 signaux) vient du dépôt GitHub OpenSourceAP/CrossSection,
sous licence GPL-2.0 (copie dans `data/LICENSE_SignalDoc_GPL2.txt`). Citation demandée :
Chen, A. Y. et Zimmermann, T. (2022), « Open Source Cross-Sectional Asset Pricing », *Critical Finance Review* 11(2), 207-264.
Les rendements sont sous licence CC BY 4.0 (fiche Hugging Face du jeu `OpenSourceAP/CrossSection`).
`data/notes_methodo.md` est rédigé par l'équipe.

## Utilisation

```bash
python run.py --level 0 "Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?"
python run.py --level 2 "Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?"
```

## Évaluation (recalcule chaque chiffre du rapport)

```bash
python eval.py --levels 0 1 2 3                  # run complet
python eval.py --levels 1 --variant bm25         # variantes du niveau 1 (un changement à la fois)
python eval.py --levels 1 --variant dense
python eval.py --levels 2 --variant controle     # variante du niveau 2
python eval.py --regrade                         # renote les réponses enregistrées, sans rappeler le LLM
python eval.py --report-only                     # régénère tableaux et analyses depuis results/results.csv
```

Le jeu de test (`testset/testset.jsonl`, 40 cas) a été écrit le 2026-12-05, avant le niveau 1, et n'est plus modifié
(voir `testset/CHANGELOG.md`). Les réponses chiffrées attendues ne sont pas écrites à la main : `eval.py` les
recalcule à partir des données (`grading.ground_truth`), avec une tolérance de ±5 %.

Par défaut, les niveaux 0 et 1 font 1 essai et les niveaux 2 et 3 en font 3 (pour pass^3). Chaque essai écrit une
ligne dans `results/results.csv` avec sa graine et sa date. Fichiers produits : `summary.csv`, `results_table.md`,
`case_by_case.md`, `objectifs.md`, `relecteur.md`, `errors_level<N>.md`. Le rapport PDF se reconstruit avec
`python scripts/build_report.py`, qui insère les chiffres de ces fichiers dans `rapport/rapport.md`.

Commencez par `--cases D01,M01,N01,A01` pour vérifier que tout tourne : ces essais partiels vont dans
`results/essais_rapides.csv` et ne touchent pas aux résultats du rapport.

## Métriques

| Mesure | Niveaux | Calcul |
|---|---|---|
| Exactitude | 0 à 3 | mots-clés (cas doc), valeur à ±5 % sur la ligne « Réponse finale » (cas chiffrés), abstention ou précision attendue |
| Recall@5 (par document) | 1 à 3 | un document = un signal (2 passages) ou une note ; part des documents attendus retrouvés dans les 5 premiers passages de chaque recherche |
| Citations correctes | 1 à 3 | au moins une citation [n] renvoie à un document attendu ; calculé aussi sur les seules réponses qui citent |
| Fidélité | 1 à 3 | part des chiffres de la réponse présents, à l'arrondi près, dans les passages ou les résultats d'outils |
| Abstention correcte | 0 à 3 | « JE NE SAIS PAS » sur les 5 cas sans réponse ; fausses abstentions sur les cas avec réponse |
| Précisions inutiles | 0 à 3 | « PRÉCISION : » alors que la question a une réponse |
| pass^3 | 2 et 3 | part des cas réussis aux 3 essais |
| Tokens, latence, coût | 0 à 3 | compteurs du client LLM |

## Choix et limites

- **Recherche hybride plutôt que dense seule** : BM25 repère les acronymes exacts (Mom12m), les embeddings les paraphrases.
- **Modèle local plutôt qu'API** : gratuit et reproductible, mais plus lent et moins à l'aise avec les outils.
- **Confirmation dans le code plutôt que dans le prompt** : le LLM ne peut pas écrire dans le registre sans accord.
- **Limites** : 40 cas seulement, un seul petit modèle, actions américaines uniquement, notation automatique stricte.

## Tests

```bash
python -m pytest -q      # LLM factice et rendements synthétiques : vérifie toute la plomberie sans GPU ni réseau
```

## Usage des assistants IA

Le code, le jeu de test et les documents ont été préparés avec l'aide de Claude (Anthropic). Le détail
(pour quoi, à quel endroit) est déclaré dans le rapport.
