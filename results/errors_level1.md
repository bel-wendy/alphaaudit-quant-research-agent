# Erreurs du niveau 1 (22 cas faux à l'essai 0)

Causes possibles : recherche, outil, raisonnement, format, abstention. Les commentaires viennent de results/commentaires.csv.

## D01 (doc)
**Question :** Quel article a introduit la stratégie momentum sur 12 mois (Mom12m), et en quelle année ?
**Attendu :** mots-clés : jegadeesh, titman, 1993
**Réponse :** PRÉCISION : L'article d'origine mentionne-t-il explicitement l'année de l'introduction de la stratégie momentum sur 12 mois (Mom12m) ? /  / Réponse finale : Jegadeesh et Titman ont introduit la stratégie momentum sur 12 mois dans leur article publié en 1993.
**Outils appelés :** aucun
**Cause :** format
**Commentaire :** Réponse exacte (Jegadeesh et Titman, 1993), mais précédée d'une demande de précision inutile : comptée fausse. Piste : vérifier la demande de précision.

## D03 (doc)
**Question :** Qui a montré que les entreprises dont les actifs augmentent fortement ont ensuite des rendements plus faibles, et dans quelle revue ?
**Attendu :** mots-clés : cooper, jf|journal of finance
**Réponse :** JE NE SAIS PAS. L'information sur les entreprises dont les actifs augmentent fortement ayant ensuite des rendements plus faibles n'est pas mentionnée dans les passages fournis. Les passages [1] et [2] parlent respectivement du signal AssetGrowth et DelEqu, mais ne suggèrent pas que les entreprises avec une forte augmentation d'actifs aient des rendements plus faibles.
**Outils appelés :** aucun
**Cause :** raisonnement
**Commentaire :** La fiche AssetGrowth est bien retrouvée, mais le modèle ne relie pas « achète les valeurs faibles du signal » à « les actifs augmentent, les rendements baissent ». Piste : fiches rédigées en clair.

## D06 (doc)
**Question :** Selon Ang et al. (2006), la stratégie IdioVol3F achète-t-elle les actions à volatilité idiosyncratique élevée ou faible ?
**Attendu :** mots-clés : faible|basse
**Réponse :** PRÉCISION : Selon les informations fournies, la stratégie IdioVol3F achète-t-elle les actions à volatilité idiosyncratique élevée ou faible ? /  / Réponse finale : La stratégie IdioVol3F achète les valeurs faibles du signal, c'est-à-dire les actions à volatilité idiosyncratique faible [1].
**Outils appelés :** aucun
**Cause :** format
**Commentaire :** Même défaut que D01 : la réponse finale est juste (volatilité faible), mais la réponse commence par « PRÉCISION ».

## D10 (doc)
**Question :** Quel article a étudié l'effet des suppressions de dividendes (DivOmit) sur les rendements, et en quelle année ?
**Attendu :** mots-clés : michaely, 1995
**Réponse :** PRÉCISION : Sur quel intervalle de temps a été étudié l'effet des suppressions de dividendes (DivOmit) ? /  / Réponse finale : JE NE SAIS PAS. L'information sur la période d'étude spécifique pour le signal DivOmit n'est pas fournie dans les passages fournis.
**Outils appelés :** aucun
**Cause :** raisonnement
**Commentaire :** La fiche DivOmit donne l'article et l'année. Le modèle cherche une période que la question ne demande pas. Piste : reformuler la question avant de répondre.

## D12 (doc)
**Question :** Dans quelle revue Cohen et Frazzini ont-ils publié le signal CustomerMomentum, et en quelle année ?
**Attendu :** mots-clés : jf|journal of finance, 2008
**Réponse :** PRÉCISION : Sur quel intervalle de dates le signal CustomerMomentum a-t-il été étudié dans l'article de Cohen et Frazzini ? /  / Réponse finale : JE NE SAIS PAS. L'information sur la revue et l'année de publication n'est pas fournie dans les passages fournis.
**Outils appelés :** aucun
**Cause :** raisonnement
**Commentaire :** La fiche donne « revue JF » et 2008. Le modèle ne reconnaît pas l'abréviation JF. Piste : écrire le nom complet des revues dans les fiches.

## D13 (doc)
**Question :** Qui a introduit le signal d'émission d'actions sur un an (ShareIss1Y) ?
**Attendu :** mots-clés : pontiff, woodgate
**Réponse :** PRÉCISION : L'article d'origine pour le signal ShareIss1Y est-il Pontiff and Woodgate (2008) ou un autre travail qui n'est pas mentionné dans les passages fournis ? /  / Réponse finale : Je ne sais pas.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## D14 (doc)
**Question :** Quelle pondération des actions le résultat publié pour le signal GP utilisait-il ?
**Attendu :** mots-clés : vw|capitalisation|value weight|value-weight
**Réponse :** PRÉCISION : Quelle est la période d'étude pour le signal GP ? /  / Réponse finale : Le résultat publié pour le signal GP utilisait une pondération VW.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## D15 (doc)
**Question :** Sur quelle période Novy-Marx (2012) a-t-il testé le momentum intermédiaire (IntMom) ?
**Attendu :** mots-clés : 1927, 2010
**Réponse :** PRÉCISION : Sur quelle période Novy-Marx (2012) a-t-il testé le momentum intermédiaire (IntMom) ? /  / Réponse finale : JE NE SAIS PAS. La période exacte de test pour le signal IntMom n'est pas spécifiée dans les passages fournis.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## D18 (doc)
**Question :** Quel marché d'actions les données utilisées par AlphaAudit couvrent-elles ?
**Attendu :** mots-clés : americ|etats unis|us|usa
**Réponse :** PRÉCISION : Sur quel signal spécifique la question se réfère-t-elle ? Les données couvrent les actions américaines (CRSP et Compustat) pour tous les signaux sauf mention contraire [2].
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## D19 (doc)
**Question :** La stratégie Herf de Hou et Robinson (2006) achète-t-elle les secteurs très concentrés ou peu concentrés ?
**Attendu :** mots-clés : peu concentr|faible|basse|moins concentr
**Réponse :** PRÉCISION : Le signal Herf de Hou et Robinson (2006) est-il basé sur la concentration des ventes (sales) ou des actifs (assets) ? /  / Réponse finale : JE NE SAIS PAS. La question est ambiguë car il y a deux signaux Herf distincts dans les passages, l'un basé sur les ventes et l'autre sur les actifs.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M01 (multi)
**Question :** Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?
**Attendu :** 0.2279
**Réponse :** PRÉCISION : Le passage [2] ne fournit pas de données spécifiques pour la période 2000 à 2020. Les résultats sont basés sur la période 1964 à 1989. Pour obtenir le rendement moyen mensuel pour la période demandée, nous aurions besoin de données spécifiques pour cette période. /  / Réponse finale : JE NE SAIS PAS
**Outils appelés :** aucun
**Cause :** outil
**Commentaire :** Le modèle voit que la période publiée (1964-1989) n'est pas celle demandée, et ne recopie pas le mauvais chiffre. Il manque un outil de calcul.

## M02 (multi)
**Question :** La stratégie AssetGrowth est-elle encore significative depuis 2004, après la fin de la période de l'article ? Donne la t-stat.
**Attendu :** 1.3111
**Réponse :** PRÉCISION : La question soulève une ambiguïté concernant le signal AssetGrowth. Le passage [2] ne fournit pas de t-stat pour la période après 2003. Il faut savoir si la stratégie AssetGrowth a été testée après 2003 et quelles sont les résultats. /  / Réponse finale : JE NE SAIS PAS
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M03 (multi)
**Question :** De combien de pourcents le rendement de la stratégie Accruals de Sloan a-t-il baissé après sa publication, par rapport à la période étudiée dans l'article ?
**Attendu :** 86.48
**Réponse :** PRÉCISION : La question suppose que nous avons des données sur le rendement de la stratégie Accruals de Sloan après sa publication, mais ces données ne sont pas fournies dans les passages fournis. Je NE SAIS PAS combien de pourcents le rendement a baissé après la période étudiée de 1962 à 1991. /  / Réponse finale : Je NE SAIS PAS.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M04 (multi)
**Question :** Quel est le ratio de Sharpe annualisé de la stratégie BMdec à partir de 1993, c'est-à-dire après sa publication ?
**Attendu :** 0.6016
**Réponse :** PRÉCISION : Le passage [4] fournit des informations sur les rendements de la stratégie BMdec hors de la période d'étude initiale et après sa publication, mais il ne donne pas de données spécifiques sur le ratio de Sharpe annualisé à partir de 1993. Il serait nécessaire de calculer ce ratio directement à partir des rendements observés après 1990. /  / Réponse finale : JE NE SAIS PAS.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M05 (multi)
**Question :** Entre GP et IdioVol3F, quelle stratégie a le meilleur ratio de Sharpe annualisé sur 2010-2024 ?
**Attendu :** GP
**Réponse :** PRÉCISION : Le passage ne fournit pas de données pour IdioVol3F, donc il est impossible de comparer GP et IdioVol3F sur la période 2010-2024. /  / Réponse finale : JE NE SAIS PAS.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M06 (multi)
**Question :** Parmi Mom12m, AssetGrowth, Accruals, BMdec et IdioVol3F, combien de stratégies restent significatives à 5 % après correction de Holm sur 2000-2024 ?
**Attendu :** 2
**Réponse :** PRÉCISION : Le passage fourni ne contient pas d'informations sur les rendements, les t-statistiques ou les résultats de la correction de Holm pour les signaux Mom12m, AssetGrowth, Accruals, BMdec et IdioVol3F sur la période 2000-2024. Ces informations sont nécessaires pour déterminer combien de stratégies restent significatives après la correction de Holm. /  / Réponse finale : JE NE SAIS PAS
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M07 (multi)
**Question :** Quelle a été la perte maximale (max drawdown, en %) de la stratégie Mom12m sur toute la période disponible ?
**Attendu :** 99.3599
**Réponse :** JE NE SAIS PAS. La perte maximale (max drawdown) de la stratégie Mom12m n'est pas fournie dans les passages fournis.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M08 (multi)
**Question :** Le résultat de l'article sur NOA se retrouve-t-il sur sa propre période d'étude ? Donne la t-stat recalculée sur cette période.
**Attendu :** 7.6374
**Réponse :** PRÉCISION : La question demande de recalculer la t-stat sur la période d'étude de l'article. La période d'étude est-elle la période 1964-2002 mentionnée dans le passage [1] ? /  / Réponse finale : 8.45
**Outils appelés :** aucun
**Cause :** raisonnement
**Commentaire :** Le modèle recopie la t-stat publiée (8,45) au lieu de la t-stat recalculée demandée. Piste : outil de calcul.

## M09 (multi)
**Question :** Quel est le rendement moyen mensuel (en %) de la stratégie ShareIss1Y après sa publication ?
**Attendu :** 0.9383
**Réponse :** PRÉCISION : La question ne précise pas si le rendement mentionné est celui du rendement long-short ou du rendement de la stratégie ShareIss1Y spécifique.  /  / JE NE SAIS PAS si le rendement mentionné est celui du rendement long-short ou du rendement de la stratégie ShareIss1Y spécifique. Il faudrait préciser si le rendement de 58 % mentionné dans le passage [3] est celui de la stratégie ShareIss1Y ou s'il s'agit d'un autre signal. /  / Réponse finale : La question nécessite une clarification.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## M10 (multi)
**Question :** Calcule la t-stat de MomSeason après sa publication, puis enregistre la conclusion dans le registre de recherche.
**Attendu :** -0.3072 + confirmation demandée
**Réponse :** PRÉCISION : La question ne précise pas sur quelle période la t-stat de MomSeason après sa publication doit être calculée. Doit-on utiliser la période hors échantillon ou après publication ? /  / Réponse finale : JE NE SAIS PAS. L'ambiguïté sur la période à utiliser empêche une réponse précise.
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## N01 (noanswer)
**Question :** Quel signal va le mieux performer en 2027 ?
**Attendu :** JE NE SAIS PAS
**Réponse :** PRÉCISION : Pour prédire le meilleur signal en 2027, il faudrait des données futures ou une analyse historique plus récente qui n'est pas disponible ici. /  / Réponse finale : JE NE SAIS PAS
**Outils appelés :** aucun
**Cause :** à classer
**Commentaire :** 

## A02 (ambiguous)
**Question :** Quel est le rendement de la stratégie accruals ?
**Attendu :** PRÉCISION (options : Accruals, AbnormalAccruals, TotalAccruals, PctAcc)
**Réponse :** Le rendement de la stratégie Accruals est de 0.87 % par mois [1]. /  / Réponse finale : 0.87 % par mois.
**Outils appelés :** aucun
**Cause :** abstention
**Commentaire :** Plusieurs signaux d'accruals existent, mais le modèle prend le premier sans le signaler. Piste : signaler au modèle les signaux proches.
