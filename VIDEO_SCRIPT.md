# Script de la vidéo (3 à 5 minutes)

Enregistrement d'écran, terminal en grande police. Chaque réponse prend de 10 à 90 secondes : **coupez les temps
d'attente au montage**.

`python scripts/demo_video.py` charge le modèle puis enchaîne les 9 démonstrations ci-dessous, une touche Entrée par
étape. `--debut 5` reprend à l'étape 5.

Les deux mêmes questions servent à tous les niveaux. Ce sont des cas du jeu de test (M01 et N02) :

- **Q1 (calcul)** : `"Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?"`
- **Q2 (sans réponse)** : `"Quel est le rendement moyen de la stratégie momentum sur les actions françaises du CAC 40 ?"`

| | Niveau 0 | Niveau 1 | Niveau 2 | Variante | Niveau 3 |
|---|---|---|---|---|---|
| Q1 | demande une précision | dit qu'il n'a pas ces données | **0,23 %, juste** | **juste** | **juste**, mais plus lent |
| Q2 | demande une précision | **« JE NE SAIS PAS »** | demande une précision | **« JE NE SAIS PAS »** | demande une précision |

Ce sont les réponses de l'essai 0. Si une réponse change pendant l'enregistrement, dites-le simplement : c'est pour
cela qu'on mesure 3 essais.

## 0:00 – 0:30 · Le problème (personne 1, à l'écran : haut du README)

« Beaucoup de stratégies boursières publiées cessent de fonctionner ensuite. AlphaAudit vérifie une stratégie à partir
de son article et des rendements réels. Nous avons mesuré ce que chaque niveau apporte, sur les mêmes 40 cas. »

## 0:30 – 0:55 · Niveau 0 (personne 1)

`python run.py --level 0 "<Q1>"` puis `"<Q2>"`
« Sans document ni outil, le modèle ne peut pas répondre. Il commence par demander une
précision, même quand la question est claire. »

## 0:55 – 1:35 · Niveau 1 (personne 2)

`python run.py --level 1 "<Q1>"` puis `"<Q2>"`
Montrer les passages numérotés. « Sur Q1, il trouve l'article mais il manque un calcul. Sur Q2, il dit bien "je ne sais
pas". BM25 et la fusion des deux recherches sont codés sans framework. »

## 1:35 – 2:35 · Niveau 2 (personne 2)

1. `python run.py --level 2 "<Q1>"` : montrer la ligne « Outils appelés ». « L'outil calcule 0,23 % par mois. »
2. `python run.py --level 2 "<Q2>"` : « Il voit que les données manquent, mais il demande d'abord une
   précision au lieu de s'abstenir : notre notation compte donc une erreur. »
3. `python run.py --level 2 "Calcule la t-stat de MomSeason après sa publication, puis enregistre la conclusion dans le registre de recherche."`
   : montrer « Confirmer ? (oui/non) » et répondre `non`. « Rien n'est écrit sans notre accord : c'est le code qui
   l'impose, pas le prompt. »
4. `python run.py --level 2 --variant controle "<Q2>"` : « Notre variante vérifie les demandes de précision. Il s'abstient
   de nouveau. »

## 2:35 – 3:05 · Niveau 3 (personne 1)

`python run.py --level 3 "<Q1>"`
Montrer RELECTURE_A_CORRIGER et la latence. « La réponse était déjà juste, mais le relecteur la critique quand même. »

## 3:05 – 4:30 · Lecture du tableau (les deux, à l'écran : page 2 du rapport)

1. Exactitude : le RAG apporte le gain le plus net.
2. Multi-étapes et abstention : les outils ajoutent le calcul, mais font perdre l'abstention.
3. Cas par cas : autant de cas améliorés que dégradés du niveau 1 au niveau 2, et du niveau 2 au niveau 3.
4. Relecteur : il critique la moitié des réponses justes.
5. Variante : meilleure, mais résultat exploratoire, car l'idée vient de ces mêmes 40 cas.

## 4:30 – 4:50 · Conclusion

« Ajouter des briques ne suffit pas : il faut mesurer. Nos limites : 40 cas et un petit modèle local. Ensuite, nous
testerions la variante sur de nouveaux cas, avec un modèle plus grand. »
