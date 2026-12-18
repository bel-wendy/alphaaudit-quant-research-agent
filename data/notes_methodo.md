# Notes méthodologiques (rédigées par l'équipe AlphaAudit)

## Portefeuille long-short
Pour chaque signal, les actions sont classées selon la valeur du signal. Le portefeuille long-short achète les actions du groupe qui doit le mieux performer et vend celles du groupe qui doit le moins bien performer. Son rendement mensuel, exprimé en % par mois, mesure le gain de la stratégie. Le sens (Sign) indique si l'on achète les valeurs hautes (+1) ou basses (-1) du signal.

## t-stat d'un rendement moyen
La t-stat vaut le rendement moyen divisé par son erreur type (écart type divisé par la racine du nombre de mois). Une t-stat supérieure à 1,96 correspond à un seuil de 5 % pour un seul test. Plus la t-stat est grande, moins le résultat a de chances d'être dû au hasard.

## Ratio de Sharpe annualisé
Le ratio de Sharpe annualisé vaut le rendement moyen mensuel divisé par l'écart type mensuel, multiplié par la racine de 12. Il mesure le gain obtenu par unité de risque.

## Perte maximale (max drawdown)
La perte maximale est la plus forte baisse, en %, de la valeur cumulée de la stratégie entre un sommet et le creux qui suit.

## Tests multiples
Quand on teste des centaines de signaux, certains paraissent significatifs par pure chance. Harvey, Liu et Zhu (2016) proposent d'exiger une t-stat supérieure à 3. La correction de Holm ajuste les p-valeurs : on les trie par ordre croissant et on multiplie la i-ème par (m - i + 1), où m est le nombre de tests, en gardant des valeurs croissantes.

## Avant et après publication
McLean et Pontiff (2016) comparent trois périodes : la période étudiée dans l'article (in-sample), la période entre la fin de l'échantillon et la publication (hors échantillon), et la période après publication. Ils trouvent des rendements plus faibles de 26 % hors échantillon et de 58 % après publication. La baisse après publication se calcule comme (moyenne in-sample - moyenne après publication) / moyenne in-sample.

## Couverture des données
Les données couvrent les actions américaines (CRSP et Compustat) avec une fréquence mensuelle. Elles ne couvrent ni les actions françaises ou européennes, ni les cryptomonnaies, ni les obligations, et ne permettent pas de prédire les rendements futurs.
