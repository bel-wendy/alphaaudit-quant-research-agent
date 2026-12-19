"""Évaluation d'AlphaAudit : exécute les niveaux sur le jeu de test et recalcule tous les chiffres du rapport.

Exemples :
  python eval.py --levels 0 1 2 3                # run complet (1 essai aux niveaux 0-1, 3 essais aux niveaux 2-3)
  python eval.py --levels 1 --variant bm25       # variante du niveau 1 (un seul changement : la recherche)
  python eval.py --levels 2 --variant controle   # variante du niveau 2 (un seul changement : un contrôle)
  python eval.py --levels 2 --cases M01,M03      # quelques cas seulement
  python eval.py --levels 2 3 --resume 20261218-220000   # reprend un run interrompu (PC éteint...)
  python eval.py --regrade                       # renote les réponses enregistrées après une correction de grading.py
  python eval.py --report-only                   # recalcule tableaux et analyses depuis results/results.csv

Avec --cases, les lignes vont dans results/essais_rapides.csv : un essai partiel ne doit pas remplacer
un run complet dans les tableaux du rapport.

Sorties dans results/ :
  results.csv          une ligne par essai (graine, date, niveau, variante, métriques, réponse)
  summary.csv          une ligne par niveau / variante
  results_table.md     tableau du rapport
  case_by_case.md      cas améliorés / dégradés d'un niveau à l'autre, et entre variantes du niveau 1
  objectifs.md         objectifs chiffrés de la fiche de thème : atteints ou non
  relecteur.md         effet du relecteur (niveau 3) sur les réponses justes et fausses du niveau 2
  errors_level<N>.md   erreurs commentées (les commentaires sont lus dans results/commentaires.csv)
"""
import argparse
import csv
import json
import math
from datetime import datetime

from alphaaudit import config, grading
from alphaaudit.config import RESULTS_DIR, RETURNS_PATH
from alphaaudit.finance import load_returns

TESTSET = config.ROOT / "testset" / "testset.jsonl"
RESULTS = RESULTS_DIR / "results.csv"
QUICK_RESULTS = RESULTS_DIR / "essais_rapides.csv"
COMMENTS = config.ROOT / "results" / "commentaires.csv"   # colonnes : niveau, cas, categorie, commentaire
DEFAULT_TRIALS = {0: 1, 1: 1, 2: 3, 3: 3}
FIELDS = ["run_id", "timestamp", "level", "variant", "model", "seed", "case_id", "case_type", "trial",
          "correct", "abstained", "clarified", "recall_at_5", "citation_valid", "citation_ok",
          "faithfulness", "confirmation_requested", "tokens_in", "tokens_out", "latency_s", "cost_eur",
          "llm_calls", "tool_calls", "answer"]


def load_cases(selection=None):
    cases = [json.loads(line) for line in open(TESTSET, encoding="utf-8")]
    if selection:
        wanted = set(selection.split(","))
        cases = [c for c in cases if c["id"] in wanted]
    return cases


def expected_text(case, truth):
    e = case["expected"]
    if e["kind"] == "keywords":
        return "mots-clés : " + ", ".join(e["keywords"])
    if e["kind"] == "abstain":
        return "JE NE SAIS PAS"
    if e["kind"] == "clarify":
        return "PRÉCISION (options : " + ", ".join(e["options"]) + ")"
    extra = " + confirmation demandée" if e.get("requires_confirmation") else ""
    return f"{truth}{extra}"


# ---------------------------------------------------------------- exécution
def already_done(path, run_id):
    """Essais déjà écrits pour ce run : {(niveau, essai, cas)}."""
    with open(path, encoding="utf-8") as f:
        return {(int(r["level"]), int(r["trial"]), r["case_id"])
                for r in csv.DictReader(f) if r["run_id"] == run_id}


def run(levels, trials, variant, selection, embedder=None, llm_factory=None, returns=None,
        output=None, resume=None):
    from alphaaudit.factory import build
    from alphaaudit.llm import LLM

    cases = load_cases(selection)
    output = output or RESULTS
    run_id = resume or datetime.now().strftime("%Y%m%d-%H%M%S")
    done = already_done(output, run_id) if resume else set()
    if resume and not done:
        raise SystemExit(f"Aucune ligne pour le run {resume} dans {output}.")
    if returns is None and RETURNS_PATH.exists():
        returns = load_returns()
    RESULTS_DIR.mkdir(exist_ok=True)
    new_file = not output.exists()
    with open(output, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for level in levels:
            n_trials = trials or DEFAULT_TRIALS[level]
            for trial in range(n_trials):
                seed = config.LLM_SEED + trial
                llm = llm_factory(seed) if llm_factory else LLM(seed=seed)
                app, signaldoc = build([level], variant, llm=llm, embedder=embedder, returns=returns)
                for case in cases:
                    if (level, trial, case["id"]) in done:
                        continue
                    truth = None
                    if case["expected"].get("compute"):
                        if returns is None:
                            print(f"  {case['id']} ignoré : données de rendements absentes")
                            continue
                        truth = grading.ground_truth(case["expected"], returns, signaldoc)
                    out = app.ask(case["question"], level)
                    correct = grading.is_correct(case, out, truth)
                    valid, cited_docs = grading.citations(out)
                    gold = case["gold_docs"]
                    row = {
                        "run_id": run_id, "timestamp": datetime.now().isoformat(timespec="seconds"),
                        "level": level, "variant": variant if level >= 1 else "-", "model": llm.model,
                        "seed": seed, "case_id": case["id"], "case_type": case["type"], "trial": trial,
                        "correct": int(correct),
                        "abstained": int(grading.abstained(out["answer"])),
                        "clarified": int(grading.clarified(out["answer"])),
                        "recall_at_5": grading.recall_at_k(gold, out["retrieved_docs"]) if level >= 1 else "",
                        "citation_valid": valid if level >= 1 else "",
                        "citation_ok": (int(any(d in gold for d in cited_docs)) if (level >= 1 and gold) else ""),
                        "faithfulness": grading.faithfulness(
                            out["answer"], out["evidence"] + "\n" + case["question"]) if level >= 1 else "",
                        "confirmation_requested": int(out["confirmation_requested"]),
                        "tokens_in": out["tokens_in"], "tokens_out": out["tokens_out"],
                        "latency_s": out["latency_s"], "cost_eur": round(out["cost"], 6),
                        "llm_calls": out["llm_calls"], "tool_calls": "|".join(out["tool_calls"]),
                        "answer": out["answer"].replace("\n", " ⏎ "),
                    }
                    writer.writerow(row)
                    f.flush()
                    print(f"niveau {level} essai {trial} {case['id']:>4} correct={int(correct)} "
                          f"({out['latency_s']:.1f} s)")
    return run_id


def regrade():
    """Renote les réponses enregistrées avec la version actuelle de grading.py, sans rappeler le LLM."""
    from alphaaudit.corpus import load_signaldoc
    cases, returns, signaldoc = {c["id"]: c for c in load_cases()}, load_returns(), load_signaldoc()
    with open(RESULTS, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    changed = []
    for r in rows:
        case, answer = cases[r["case_id"]], r["answer"].replace(" ⏎ ", "\n")
        out = {"answer": answer, "confirmation_requested": r["confirmation_requested"] == "1"}
        truth = grading.ground_truth(case["expected"], returns, signaldoc)
        correct = str(int(grading.is_correct(case, out, truth)))
        if correct != r["correct"]:
            changed.append(f"N{r['level']} {r['variant']} {r['case_id']} essai {r['trial']} : {r['correct']} -> {correct}")
        r.update(correct=correct, abstained=int(grading.abstained(answer)), clarified=int(grading.clarified(answer)))
    with open(RESULTS, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} réponses renotées, {len(changed)} notes changées\n" + "\n".join(changed))


# ---------------------------------------------------------------- rapport
def to_float(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def latest_rows():
    """Garde, pour chaque (niveau, variante), le run le plus récent."""
    rows = list(csv.DictReader(open(RESULTS, encoding="utf-8")))
    latest = {}
    for r in rows:
        key = (r["level"], r["variant"])
        latest[key] = max(latest.get(key, ""), r["run_id"])
    return [r for r in rows if latest[(r["level"], r["variant"])] == r["run_id"]]


def summarize(rows):
    numeric_ids = {c["id"] for c in load_cases() if c["expected"]["kind"] == "numeric"}
    groups = {}
    for r in rows:
        groups.setdefault((int(r["level"]), r["variant"]), []).append(r)
    summary = []
    for (level, variant), rs in sorted(groups.items()):
        def mean(field, cond=lambda r: True):
            return grading.nanmean([to_float(r[field]) for r in rs if cond(r)])
        answerable = lambda r: r["case_type"] in ("doc", "multi")
        # Citations : on sépare « ne cite rien » et « cite mal », sur les cas qui ont un document attendu
        with_gold = [r for r in rs if r["citation_ok"] != ""]
        citing = [r for r in with_gold if not math.isnan(to_float(r["citation_valid"]))]
        silent = [r for r in with_gold if math.isnan(to_float(r["citation_valid"]))]
        by_case = {}
        for r in rs:
            by_case.setdefault(r["case_id"], []).append((int(r["trial"]), int(r["correct"])))
        trials = max(len(v) for v in by_case.values())
        pass3 = (grading.nanmean([float(all(c for _, c in sorted(v)[:3])) for v in by_case.values()
                                  if len(v) >= 3]) if trials >= 3 else float("nan"))
        summary.append({
            "niveau": level, "variante": variant, "essais": trials, "n_cas": len(by_case),
            "exactitude": mean("correct"),
            "exactitude_doc": mean("correct", lambda r: r["case_type"] == "doc"),
            "exactitude_multi": mean("correct", lambda r: r["case_type"] == "multi"),
            "exactitude_chiffree": grading.nanmean(
                [to_float(r["correct"]) for r in rs if r["case_id"] in numeric_ids]),
            "abstention_correcte": mean("correct", lambda r: r["case_type"] == "noanswer"),
            "precision_demandee": mean("correct", lambda r: r["case_type"] == "ambiguous"),
            "fausses_abstentions": mean("abstained", answerable),
            "precisions_inutiles": mean("clarified", answerable),
            "recall_at_5": mean("recall_at_5"),
            "citations_correctes": mean("citation_ok"),
            "sans_citation": len(silent) / len(with_gold) if with_gold else float("nan"),
            "sans_citation_refus": grading.nanmean(   # abstentions et demandes de précision
                [float("1" in (r["abstained"], r["clarified"])) for r in silent]),
            "citations_correctes_si_citees": grading.nanmean([to_float(r["citation_ok"]) for r in citing]),
            "citations_valides": mean("citation_valid"),
            "fidelite": mean("faithfulness"),
            "pass_hat_3": pass3,
            "tokens_moyens": mean("tokens_in") + mean("tokens_out"),
            "latence_moyenne_s": mean("latency_s"),
            "cout_total_eur": sum(to_float(r["cost_eur"]) for r in rs),
        })
    return summary


def fmt(x, pct=False):
    if isinstance(x, str):
        return x
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if pct:
        return f"{100 * x:.0f} %"
    return f"{x:.2f}" if isinstance(x, float) else str(x)


def case_majority(rows):
    """Pour chaque (niveau, variante, cas) : correct si au moins la moitié des essais le sont."""
    acc = {}
    for r in rows:
        acc.setdefault((int(r["level"]), r["variant"], r["case_id"]), []).append(int(r["correct"]))
    return {k: (sum(v) / len(v) >= 0.5) for k, v in acc.items()}


def sign_test(up, down):
    """Test du signe bilatéral exact : si les deux systèmes se valaient, un changement aurait une chance
    sur deux d'être une amélioration. Renvoie la probabilité d'un écart au moins aussi grand."""
    n = up + down
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(up, down) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def compare_cases(maj, a, b):
    """Compare deux (niveau, variante) cas par cas : (cas améliorés, cas dégradés, nombre de cas communs)."""
    ids = sorted({k[2] for k in maj if k[:2] == a} & {k[2] for k in maj if k[:2] == b})
    up = [i for i in ids if not maj[(*a, i)] and maj[(*b, i)]]
    down = [i for i in ids if maj[(*a, i)] and not maj[(*b, i)]]
    return up, down, len(ids)


def write_objectives(summary):
    """Compare les mesures aux objectifs chiffrés de la fiche de thème (6 décembre)."""
    main = {s["niveau"]: s for s in summary if s["variante"] in ("-", "hybrid")}
    goals = [(0, "exactitude", "<", 0.30, "Hypothèse : exactitude du niveau 0 sous 30 %"),
             (1, "recall_at_5", ">=", 0.80, "Recall@5 du niveau 1 d'au moins 80 %"),
             (2, "exactitude", ">=", 0.75, "Exactitude du niveau 2 d'au moins 75 %"),
             (2, "exactitude_chiffree", ">=", 0.80, "Réponses chiffrées du niveau 2 à ±5 % : au moins 80 %"),
             (2, "abstention_correcte", ">=", 0.80, "Abstentions correctes du niveau 2 : au moins 4 sur 5")]
    lines = ["| Objectif de la fiche de thème | Mesuré | Atteint |", "|---|---|---|"]
    for level, field, op, target, text in goals:
        if level in main:
            x = main[level][field]
            ok = x < target if op == "<" else x >= target
            lines.append(f"| {text} | {fmt(x, pct=True)} | {'oui' if ok else 'non'} |")
    (RESULTS_DIR / "objectifs.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_reviewer_effect(rows):
    """Que fait le relecteur ? On compare les niveaux 2 et 3 essai par essai (même cas, même graine)."""
    level2 = {(r["case_id"], r["trial"]): r["correct"] for r in rows
              if r["level"] == "2" and r["variant"] == "hybrid"}
    level3 = [r for r in rows if r["level"] == "3" and (r["case_id"], r["trial"]) in level2]
    lines = ["| Réponse du niveau 2 | Essais | Critiquées par le relecteur | Justes au niveau 3 |", "|---|---|---|---|"]
    for value, label in (("1", "juste"), ("0", "fausse")):
        group = [r for r in level3 if level2[(r["case_id"], r["trial"])] == value]
        criticized = sum("RELECTURE_A_CORRIGER" in r["tool_calls"] for r in group)
        lines.append(f"| {label} | {len(group)} | {criticized} | {sum(r['correct'] == '1' for r in group)} |")
    (RESULTS_DIR / "relecteur.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def load_comments():
    """Commentaires d'erreurs écrits à la main : {(niveau, cas): (catégorie, commentaire)}."""
    if not COMMENTS.exists():
        return {}
    with open(COMMENTS, encoding="utf-8") as f:
        return {(int(r["niveau"]), r["cas"]): (r["categorie"], r["commentaire"]) for r in csv.DictReader(f)}


TABLE_ROWS = [  # (colonne de summary.csv, libellé, format)
    ("exactitude", "Exactitude globale (40 cas)", "pct"),
    ("exactitude_doc", "– réponse dans les documents (20)", "pct"),
    ("exactitude_multi", "– multi-étapes (10)", "pct"),
    ("exactitude_chiffree", "– dont réponses chiffrées à ±5 % (8)", "pct"),
    ("abstention_correcte", "– abstention correcte, sans réponse (5)", "pct"),
    ("precision_demandee", "– précision demandée, ambigus (5)", "pct"),
    ("fausses_abstentions", "Fausses abstentions (30 cas avec réponse)", "pct"),
    ("precisions_inutiles", "Précisions inutiles (30 cas avec réponse)", "pct"),
    ("recall_at_5", "Recall@5 (par document)", "pct"),
    ("citations_correctes", "Citations correctes", "pct"),
    ("citations_correctes_si_citees", "– parmi les réponses qui citent", "pct"),
    ("fidelite", "Fidélité des chiffres", "pct"),
    ("pass_hat_3", "pass^3 (réussi aux 3 essais)", "pct"),
    ("tokens_moyens", "Tokens par demande", "entier"),
    ("latence_moyenne_s", "Latence par demande (s)", "entier"),
    ("cout_total_eur", "Coût d'API total (€)", "decimal"),
]


def column_name(level, variant):
    return f"N{level}" if variant in ("-", "hybrid") else f"N{level} {variant}"


def write_results_table(summary):
    """Une ligne par mesure, une colonne par niveau ou variante (la variante du niveau 2 après le niveau 2)."""
    summary = sorted(summary, key=lambda s: (s["niveau"], s["variante"] == "controle"))
    lines = ["| Mesure | " + " | ".join(column_name(s["niveau"], s["variante"]) for s in summary) + " |",
             "|---|" + "---|" * len(summary)]
    for field, label, kind in TABLE_ROWS:
        values = []
        for s in summary:
            x = s[field]
            values.append(f"{x:.0f}" if kind == "entier" and not math.isnan(x) else fmt(x, pct=kind == "pct"))
        lines.append(f"| {label} | " + " | ".join(values) + " |")
    (RESULTS_DIR / "results_table.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def report():
    rows = latest_rows()
    summary = summarize(rows)
    with open(RESULTS_DIR / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)

    write_results_table(summary)

    # Comparaison cas par cas entre niveaux successifs (variante principale = la plus récente par niveau)
    maj = case_majority(rows)
    main_variant = {}  # variante principale : 'hybrid' si elle existe, sinon la plus récente
    for r in sorted(rows, key=lambda r: r["run_id"]):
        lv = int(r["level"])
        if main_variant.get(lv) != "hybrid":
            main_variant[lv] = r["variant"]
    levels = sorted(main_variant)
    pairs = [(f"niveau {a} → {b}", (a, main_variant[a]), (b, main_variant[b]))
             for a, b in zip(levels, levels[1:])]
    variants = {s["variante"] for s in summary if s["niveau"] == 1}
    pairs += [(f"niveau 1 : {v} → hybrid", (1, v), (1, "hybrid"))
              for v in ("bm25", "dense") if {v, "hybrid"} <= variants]
    if {(2, "hybrid"), (2, "controle")} <= {(s["niveau"], s["variante"]) for s in summary}:
        pairs.append(("niveau 2 : hybrid → controle", (2, "hybrid"), (2, "controle")))
    cbc = ["| Passage | Améliorés | Dégradés | Inchangés | p (test du signe) |", "|---|---|---|---|---|"]
    detail = []
    for name, a, b in pairs:
        up, down, n = compare_cases(maj, a, b)
        cbc.append(f"| {name} | {len(up)} | {len(down)} | {n - len(up) - len(down)} "
                   f"| {sign_test(len(up), len(down)):.3f} |")
        detail.append(f"- {name} : améliorés {', '.join(up) or 'aucun'} ; dégradés {', '.join(down) or 'aucun'}")
    (RESULTS_DIR / "case_by_case.md").write_text("\n".join(cbc + [""] + detail) + "\n", encoding="utf-8")
    write_objectives(summary)
    write_reviewer_effect(rows)

    # Erreurs à commenter
    comments = load_comments()
    cases = {c["id"]: c for c in load_cases()}
    returns = load_returns() if RETURNS_PATH.exists() else None
    from alphaaudit.corpus import load_signaldoc
    signaldoc = load_signaldoc()
    for level in levels:
        errs = [r for r in rows if int(r["level"]) == level and r["variant"] == main_variant[level]
                and r["trial"] == "0" and r["correct"] == "0"]
        out = [f"# Erreurs du niveau {level} ({len(errs)} cas faux à l'essai 0)\n",
               "Causes possibles : recherche, outil, raisonnement, format, abstention. "
               "Les commentaires viennent de results/commentaires.csv.\n"]
        for r in errs:
            category, comment = comments.get((level, r["case_id"]), ("à classer", ""))
            case = cases[r["case_id"]]
            truth = None
            if case["expected"].get("compute") and returns is not None:
                truth = grading.ground_truth(case["expected"], returns, signaldoc)
            out += [f"## {r['case_id']} ({r['case_type']})", f"**Question :** {case['question']}",
                    f"**Attendu :** {expected_text(case, truth)}",
                    f"**Réponse :** {r['answer'].replace(' ⏎ ', ' / ')}",
                    f"**Outils appelés :** {r['tool_calls'] or 'aucun'}", f"**Cause :** {category}", f"**Commentaire :** {comment}", ""]
        (RESULTS_DIR / f"errors_level{level}.md").write_text("\n".join(out), encoding="utf-8")

    print()
    print("\n".join(cbc))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--levels", type=int, nargs="+", default=[0, 1, 2, 3])
    p.add_argument("--trials", type=int, default=None, help="force le nombre d'essais pour tous les niveaux")
    p.add_argument("--variant", default="hybrid", choices=["bm25", "dense", "hybrid", "controle"])
    p.add_argument("--cases", default=None, help="ex. D01,M03")
    p.add_argument("--resume", default=None, help="run_id d'un run interrompu à compléter")
    p.add_argument("--report-only", action="store_true")
    p.add_argument("--regrade", action="store_true", help="renote les réponses de results.csv, sans LLM")
    args = p.parse_args()
    if args.variant == "controle" and args.levels != [2]:
        p.error("la variante « controle » ne concerne que le niveau 2 : ajoutez --levels 2")
    if args.regrade:
        regrade()
    elif not args.report_only:
        output = QUICK_RESULTS if args.cases else RESULTS
        run(args.levels, args.trials, args.variant, args.cases, output=output, resume=args.resume)
        if args.cases:
            print(f"Essai partiel écrit dans {output}")
            return
    report()


if __name__ == "__main__":
    main()
