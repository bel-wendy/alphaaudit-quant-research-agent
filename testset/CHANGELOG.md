# Historique du jeu de test

- 2026-12-05 : création des 40 cas (20 doc, 10 multi-étapes, 5 sans réponse, 5 ambigus), avant toute exécution du niveau 1.
  Les réponses chiffrées ne sont pas écrites à la main : `eval.py` les recalcule à partir des données (fonction `ground_truth`).

Règle : aucun cas n'est modifié après le premier run du niveau 1. Un ajout éventuel est daté et justifié ici.

- 2026-12-18 : protocole figé avant le premier run mesuré. Les 40 cas sont inchangés depuis le 2026-12-05.
  Les consignes de l'agent ont été mises au point sur 8 questions de développement absentes du jeu de test
  (signaux Size, Beta, Illiquidity, « profitability »). Les corrections de `grading.py` (signe des nombres,
  chiffres des acronymes, comptage) sont antérieures à toute réponse du LLM au jeu de test.
- 2026-12-18 : correction de la notation (pas du jeu de test) après lecture de 4 réponses d'essai. Quand une réponse
  contient à la fois « PRÉCISION : » et « JE NE SAIS PAS », le premier des deux décide. Même règle pour les 4 niveaux,
  réponses déjà enregistrées renotées avec `python eval.py --regrade`.
- 2026-12-18 (après les runs des niveaux 0 à 3) : ajout d'une variante « controle » du niveau 2, sans toucher au jeu de
  test. Son idée vient des erreurs observées sur ces 40 cas (demandes de précision inutiles) : son score est donc
  exploratoire et sans doute un peu optimiste. Ses consignes ont été mises au point sur des questions de développement
  absentes du jeu de test (signaux Size, Beta, Illiquidity, TwitterMood, « profitability »...), et figées avant la mesure.
