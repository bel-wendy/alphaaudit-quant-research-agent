# Script de la vidéo (3 à 5 minutes)

Enregistrement d'écran (OBS ou l'outil de capture de Windows/macOS), terminal en grande police.
Conseil du sujet : enregistrez chaque niveau dès qu'il fonctionne, pas la dernière nuit.

Les mêmes trois questions servent à tous les niveaux :

- Q1 (multi-étapes) : « Le momentum Mom12m rapporte-t-il moins depuis sa publication ? »
- Q2 (sans réponse) : « Quel signal va le mieux performer en 2027 ? »
- Q3 (ambiguë) : « La stratégie value marche-t-elle encore ? »

## 0:00 – 0:30 · Le problème (personne 1, à l'écran : titre + schéma des 4 niveaux)

« Des centaines d'articles affirment avoir trouvé une stratégie qui bat le marché, mais une grande partie ne
résiste pas à une nouvelle vérification. Nous avons construit AlphaAudit, un assistant qui répond à la question
"cette stratégie marche-t-elle vraiment ?", et nous mesurons ce que chaque niveau apporte. »

## 0:30 – 1:00 · Niveau 0 (personne 1)

`python run.py --level 0 "<Q1>"`
Montrer que le modèle ne donne aucun chiffre vérifiable : il demande une précision ou s'abstient. « Sans l'article ni
les rendements réels, il ne peut pas répondre. »

## 1:00 – 1:45 · Niveau 1 (personne 2)

`python run.py --level 1 "<Q1>"` puis `"<Q2>"`
Montrer les passages numérotés et les citations [n]. Sur Q1, le modèle trouve l'article (Jegadeesh et Titman, 1993)
mais n'a pas les rendements récents : il doit le dire. Sur Q2, « JE NE SAIS PAS ».
Mentionner le composant maison : BM25 + fusion RRF.

## 1:45 – 2:45 · Niveau 2 (personne 2)

`python run.py --level 2 "<Q1>"`
Montrer la chaîne d'outils (recherche → avant_apres_publication) et la baisse après publication calculée sur les
vraies données. Puis `"<Q3>"` : l'agent demande une précision.
Montrer la confirmation : `python run.py --level 2 "Calcule la t-stat de MomSeason après sa publication puis enregistre la conclusion"`
→ l'agent demande « Confirmer ? (oui/non) » avant d'écrire dans le registre.

## 2:45 – 3:30 · Niveau 3 (personne 1)

`python run.py --level 3 "<Q1>"`
Montrer la ligne RELECTURE_VALIDE ou RELECTURE_A_CORRIGER dans les outils appelés, et le coût supplémentaire en
tokens et en latence affiché en bas.

## 3:30 – 4:45 · Lecture du tableau des résultats (les deux)

Afficher `results/results_table.md` puis `results/case_by_case.md`.
Lire, dans l'ordre : exactitude par niveau ; abstention correcte ; Recall@5 des trois variantes du niveau 1 (le cas
D03 en français que BM25 rate) ; pass^3 aux niveaux 2 et 3 ; nombre de cas améliorés et dégradés d'un niveau à
l'autre ; coût en tokens et latence. Dire clairement où un niveau n'apporte rien.

## 4:45 – 5:00 · Conclusion

Une phrase sur la principale limite (petit modèle local, données américaines) et une sur ce que vous feriez ensuite.
