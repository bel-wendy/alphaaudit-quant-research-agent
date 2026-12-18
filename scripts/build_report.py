"""Construit rapport/rapport.pdf à partir de rapport/rapport.md et des sorties d'eval.py.

Aucun chiffre de résultat n'est recopié à la main : le texte contient des balises remplacées ici.
  {{N2.exactitude}}        une case de summary.csv (niveau 2, variante principale)
  {{N1-bm25.recall_at_5}}  la même chose pour une variante du niveau 1
  {{erreurs}}              le tableau des erreurs commentées (results/commentaires.csv)
  {{results_table}}        le contenu de results/results_table.md (idem case_by_case, objectifs, relecteur)

Usage :  python eval.py --report-only  puis  python scripts/build_report.py
Le PDF est imprimé par Microsoft Edge ou Chrome. Sans navigateur, ouvrir rapport.html et l'imprimer.
"""
import csv
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
REPORT_DIR = ROOT / "rapport"
RESULTS_DIR = ROOT / "results"
BROWSERS = [Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path("/usr/bin/google-chrome"), Path("/usr/bin/chromium")]
UNITS = {"tokens_moyens": "{:.0f}", "latence_moyenne_s": "{:.0f}", "cout_total_eur": "{:.2f}"}


def load_values():
    """{"N1.exactitude": "45 %", "N1-bm25.exactitude": ...} à partir de summary.csv."""
    values = {}
    with open(RESULTS_DIR / "summary.csv", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            suffix = "" if row["variante"] in ("-", "hybrid") else f"-{row['variante']}"
            for field, raw in row.items():
                if field not in ("niveau", "variante") and raw not in ("", "nan"):
                    text = UNITS[field].format(float(raw)) if field in UNITS else f"{100 * float(raw):.0f} %"
                    values[f"N{row['niveau']}{suffix}.{field}"] = text
    return values


def errors_table():
    """Tableau Markdown des erreurs commentées à la main."""
    lines = ["| Niveau | Cas | Cause | Commentaire et piste |", "|---|---|---|---|"]
    with open(RESULTS_DIR / "commentaires.csv", encoding="utf-8") as f:
        lines += [f"| {r['niveau']} | {r['cas']} | {r['categorie']} | {r['commentaire']} |"
                  for r in csv.DictReader(f)]
    return "\n".join(lines)


def fill(text):
    values = load_values()
    values["erreurs"] = errors_table()
    for name in ("results_table", "case_by_case", "objectifs", "relecteur"):
        table = (RESULTS_DIR / f"{name}.md").read_text(encoding="utf-8")
        values[name] = "\n".join(l for l in table.splitlines() if l.startswith("|"))
    unknown = set(re.findall(r"\{\{(.+?)\}\}", text)) - set(values)
    if unknown:
        raise SystemExit(f"Balises sans valeur : {sorted(unknown)}")
    text = re.sub(r"\{\{(.+?)\}\}", lambda m: values[m.group(1)], text)
    for a, b in ((" %", "\u00a0%"), ("« ", "«\u00a0"), (" »", "\u00a0»")):   # espaces insécables
        text = text.replace(a, b)
    return text


def update_readme():
    """Recopie les mesures principales de summary.csv dans le README, entre deux repères."""
    v = load_values()
    columns = [("N0", "LLM seul"), ("N1", "RAG"), ("N2", "Agent"), ("N2-controle", "Agent, variante"), ("N3", "Relecteur")]
    rows = [("exactitude", "Exactitude"), ("exactitude_multi", "Questions de calcul, multi-étapes"),
            ("abstention_correcte", "Abstention correcte"), ("latence_moyenne_s", "Secondes par question")]
    columns = [c for c in columns if f"{c[0]}.exactitude" in v]
    lines = ["| | " + " | ".join(label for _, label in columns) + " |", "|---|" + "---|" * len(columns)]
    lines += [f"| {label} | " + " | ".join(v[f"{c}.{field}"] for c, _ in columns) + " |" for field, label in rows]
    path = ROOT / "README.md"
    start, end = "<!-- RESULTATS -->", "<!-- /RESULTATS -->"
    before, rest = path.read_text(encoding="utf-8").split(start)
    path.write_text(before + start + "\n" + "\n".join(lines) + "\n" + end + rest.split(end)[1], encoding="utf-8")


def main():
    update_readme()
    text = fill((REPORT_DIR / "rapport.md").read_text(encoding="utf-8"))
    body = markdown.markdown(text, extensions=["tables", "md_in_html"])
    css = (REPORT_DIR / "style.css").read_text(encoding="utf-8")
    html = REPORT_DIR / "rapport.html"
    html.write_text(f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>AlphaAudit</title>'
                    f"<style>{css}</style></head><body>{body}</body></html>", encoding="utf-8")
    browser = next((b for b in BROWSERS if b.exists()), None)
    if browser is None:
        sys.exit(f"Aucun navigateur trouvé : ouvrez {html} et imprimez-le en PDF.")
    pdf = REPORT_DIR / "rapport.pdf"
    subprocess.run([str(browser), "--headless", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True, timeout=60)
    print("Rapport :", pdf)


if __name__ == "__main__":
    main()
