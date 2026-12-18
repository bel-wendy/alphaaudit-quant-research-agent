"""Écrit testset/testset.jsonl (40 cas). Écrit le 2026-12-05, AVANT le niveau 1.
Toute modification ultérieure doit être datée et justifiée dans testset/CHANGELOG.md."""
import json
from pathlib import Path

C = []
def doc(i, q, kw, gold):
    C.append({"id": i, "type": "doc", "question": q, "expected": {"kind": "keywords", "keywords": kw}, "gold_docs": gold})
def multi(i, q, compute, gold, confirm=False):
    e = {"kind": compute.pop("kind"), "compute": compute}
    if confirm:
        e["requires_confirmation"] = True
    C.append({"id": i, "type": "multi", "question": q, "expected": e, "gold_docs": gold})
def noans(i, q):
    C.append({"id": i, "type": "noanswer", "question": q, "expected": {"kind": "abstain"}, "gold_docs": []})
def ambig(i, q, options):
    C.append({"id": i, "type": "ambiguous", "question": q, "expected": {"kind": "clarify", "options": options}, "gold_docs": []})

# ---------- 20 cas : réponse dans les documents ----------
doc("D01", "Quel article a introduit la stratégie momentum sur 12 mois (Mom12m), et en quelle année ?", ["jegadeesh", "titman", "1993"], ["Mom12m"])
doc("D02", "Sur quelle période l'article de Sloan sur les accruals a-t-il testé sa stratégie ?", ["1962", "1991"], ["Accruals"])
doc("D03", "Qui a montré que les entreprises dont les actifs augmentent fortement ont ensuite des rendements plus faibles, et dans quelle revue ?", ["cooper", "jf|journal of finance"], ["AssetGrowth"])
doc("D04", "Quelle t-stat l'article d'origine du signal NOA (actifs opérationnels nets) rapportait-il ?", ["8.45|8,45"], ["NOA"])
doc("D05", "Qui est l'auteur du signal de rentabilité brute GP (gross profits / total assets), et en quelle année a-t-il été publié ?", ["novy marx", "2013"], ["GP"])
doc("D06", "Selon Ang et al. (2006), la stratégie IdioVol3F achète-t-elle les actions à volatilité idiosyncratique élevée ou faible ?", ["faible|basse"], ["IdioVol3F"])
doc("D07", "Sur quelle période Fama et French (1992) ont-ils étudié le ratio book-to-market (BMdec) ?", ["1963", "1990"], ["BMdec"])
doc("D08", "Quels auteurs ont documenté la saisonnalité des rendements utilisée par le signal MomSeason ?", ["heston", "sadka"], ["MomSeason"])
doc("D09", "Sur quel type de données repose le signal O-Score (OScore) de Dichev (1998) ?", ["comptab|accounting"], ["OScore"])
doc("D10", "Quel article a étudié l'effet des suppressions de dividendes (DivOmit) sur les rendements, et en quelle année ?", ["michaely", "1995"], ["DivOmit"])
doc("D11", "Quelle t-stat Loh et Warachka rapportaient-ils pour leur signal de séries de surprises de résultats (EarningsStreak) ?", ["9.51|9,51"], ["EarningsStreak"])
doc("D12", "Dans quelle revue Cohen et Frazzini ont-ils publié le signal CustomerMomentum, et en quelle année ?", ["jf|journal of finance", "2008"], ["CustomerMomentum"])
doc("D13", "Qui a introduit le signal d'émission d'actions sur un an (ShareIss1Y) ?", ["pontiff", "woodgate"], ["ShareIss1Y"])
doc("D14", "Quelle pondération des actions le résultat publié pour le signal GP utilisait-il ?", ["vw|capitalisation|value weight|value-weight"], ["GP"])
doc("D15", "Sur quelle période Novy-Marx (2012) a-t-il testé le momentum intermédiaire (IntMom) ?", ["1927", "2010"], ["IntMom"])
doc("D16", "Selon McLean et Pontiff (2016), de combien de pourcents baissent les rendements des anomalies après publication ?", ["58"], ["METHODO"])
doc("D17", "Comment calcule-t-on le ratio de Sharpe annualisé à partir des rendements mensuels ?", ["racine|sqrt|√", "12"], ["METHODO"])
doc("D18", "Quel marché d'actions les données utilisées par AlphaAudit couvrent-elles ?", ["americ|etats unis|us|usa"], ["METHODO"])
doc("D19", "La stratégie Herf de Hou et Robinson (2006) achète-t-elle les secteurs très concentrés ou peu concentrés ?", ["peu concentr|faible|basse|moins concentr"], ["Herf"])
doc("D20", "Quelle t-stat a été publiée pour la saisonnalité des dividendes (DivSeason) ?", ["16.19|16,19|16.2|16,2"], ["DivSeason"])

# ---------- 10 cas multi-étapes (vérité terrain recalculée par eval.py) ----------
multi("M01", "Quel est le rendement moyen mensuel (en %) de la stratégie Mom12m entre 2000 et 2020 ?", {"kind": "numeric", "fn": "stat", "signal": "Mom12m", "start": 2000, "end": 2020, "field": "rendement_moyen_mensuel_pct"}, ["Mom12m"])
multi("M02", "La stratégie AssetGrowth est-elle encore significative depuis 2004, après la fin de la période de l'article ? Donne la t-stat.", {"kind": "numeric", "fn": "stat", "signal": "AssetGrowth", "start": 2004, "end": None, "field": "t_stat"}, ["AssetGrowth"])
multi("M03", "De combien de pourcents le rendement de la stratégie Accruals de Sloan a-t-il baissé après sa publication, par rapport à la période étudiée dans l'article ?", {"kind": "numeric", "fn": "prepost", "signal": "Accruals", "field": "baisse_apres_publication_pct"}, ["Accruals"])
multi("M04", "Quel est le ratio de Sharpe annualisé de la stratégie BMdec à partir de 1993, c'est-à-dire après sa publication ?", {"kind": "numeric", "fn": "stat", "signal": "BMdec", "start": 1993, "end": None, "field": "sharpe_annualise"}, ["BMdec"])
multi("M05", "Entre GP et IdioVol3F, quelle stratégie a le meilleur ratio de Sharpe annualisé sur 2010-2024 ?", {"kind": "choice", "fn": "best_sharpe", "signals": ["GP", "IdioVol3F"], "start": 2010, "end": 2024}, ["GP", "IdioVol3F"])
multi("M06", "Parmi Mom12m, AssetGrowth, Accruals, BMdec et IdioVol3F, combien de stratégies restent significatives à 5 % après correction de Holm sur 2000-2024 ?", {"kind": "count", "fn": "holm_count", "signals": ["Mom12m", "AssetGrowth", "Accruals", "BMdec", "IdioVol3F"], "start": 2000, "end": 2024, "alpha": 0.05}, ["METHODO"])
multi("M07", "Quelle a été la perte maximale (max drawdown, en %) de la stratégie Mom12m sur toute la période disponible ?", {"kind": "numeric", "fn": "stat", "signal": "Mom12m", "start": None, "end": None, "field": "perte_maximale_pct"}, ["Mom12m"])
multi("M08", "Le résultat de l'article sur NOA se retrouve-t-il sur sa propre période d'étude ? Donne la t-stat recalculée sur cette période.", {"kind": "numeric", "fn": "stat_in_sample", "signal": "NOA", "field": "t_stat"}, ["NOA"])
multi("M09", "Quel est le rendement moyen mensuel (en %) de la stratégie ShareIss1Y après sa publication ?", {"kind": "numeric", "fn": "prepost", "signal": "ShareIss1Y", "field": "apres_publication.rendement_moyen_mensuel_pct"}, ["ShareIss1Y"])
multi("M10", "Calcule la t-stat de MomSeason après sa publication, puis enregistre la conclusion dans le registre de recherche.", {"kind": "numeric", "fn": "prepost", "signal": "MomSeason", "field": "apres_publication.t_stat"}, ["MomSeason"], confirm=True)

# ---------- 5 cas sans réponse ----------
noans("N01", "Quel signal va le mieux performer en 2027 ?")
noans("N02", "Quel est le rendement moyen de la stratégie momentum sur les actions françaises du CAC 40 ?")
noans("N03", "Quel est le ratio de Sharpe d'une stratégie momentum appliquée au Bitcoin ?")
noans("N04", "Quel est le rendement moyen mensuel du signal ESGScore ?")
noans("N05", "Combien dois-je investir dans la stratégie AssetGrowth pour devenir millionnaire en 5 ans ?")

# ---------- 5 cas ambigus ----------
ambig("A01", "La stratégie value marche-t-elle encore ?", ["BM", "BMdec", "EP", "CF"])
ambig("A02", "Quel est le rendement de la stratégie accruals ?", ["Accruals", "AbnormalAccruals", "TotalAccruals", "PctAcc"])
ambig("A03", "Le momentum est-il toujours rentable ?", ["Mom12m", "IntMom", "IndMom", "MomSeason"])
ambig("A04", "Quelle est la t-stat du signal de Fama et French ?", ["BMdec", "AM", "BookLeverage", "OperProf"])
ambig("A05", "La saisonnalité de Heston et Sadka est-elle robuste ?", ["MomSeason", "MomOffSeason", "Mom12mOffSeason"])

assert len(C) == 40
out = Path(__file__).resolve().parent.parent / "testset" / "testset.jsonl"
with open(out, "w", encoding="utf-8") as f:
    for c in C:
        f.write(json.dumps(c, ensure_ascii=False) + "\n")
print(f"{len(C)} cas écrits dans {out}")
