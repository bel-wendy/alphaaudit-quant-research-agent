"""Construction du corpus de passages à partir de SignalDoc.csv et des notes méthodologiques.

Chaque prédicteur donne deux passages :
  <Acronyme>#0 : fiche résumée (article, revue, période, résultat publié)
  <Acronyme>#1 : définition détaillée et notes
Les notes méthodologiques donnent un passage par section (METHODO#k).
"""
import re

import pandas as pd

from .config import NOTES_PATH, SIGNALDOC_PATH


def _fmt(value, digits=2):
    """Formate un nombre proprement, renvoie 'non renseigné' si vide."""
    if pd.isna(value) or value == "":
        return "non renseigné"
    try:
        return f"{float(value):.{digits}f}"
    except ValueError:
        return str(value)


def load_signaldoc(path=SIGNALDOC_PATH):
    doc = pd.read_csv(path)
    doc = doc[doc["Cat.Signal"] == "Predictor"].copy()
    return doc.set_index("Acronym", drop=False)


def signal_passages(row):
    sens = "achète les valeurs élevées du signal" if row["Sign"] > 0 else "achète les valeurs faibles du signal"
    fiche = (
        f"Signal {row['Acronym']} : {row['LongDescription']}. "
        f"Article d'origine : {row['Authors']} ({int(row['Year'])}), revue {row['Journal']}. "
        f"Période étudiée dans l'article : {int(row['SampleStartYear'])} à {int(row['SampleEndYear'])}. "
        f"Résultat publié : rendement long-short de {_fmt(row['Return'])} % par mois, "
        f"t-stat de {_fmt(row['T-Stat'])}. "
        f"Pondération : {row['Stock Weight']}. Sens de la stratégie : {sens} (Sign = {int(row['Sign'])}). "
        f"Type de données : {row['Cat.Data']}. Thème économique : {row['Cat.Economic']}. "
        f"Preuve dans l'article : {row['Predictability in OP']} ; {row['Evidence Summary']}."
    )
    notes = row["Notes"] if isinstance(row["Notes"], str) else ""
    definition = (
        f"Définition détaillée du signal {row['Acronym']} ({row['LongDescription']}, "
        f"{row['Authors']} {int(row['Year'])}) : {row['Detailed Definition']} {notes}"
    )
    return [
        {"id": f"{row['Acronym']}#0", "doc": row["Acronym"], "text": fiche},
        {"id": f"{row['Acronym']}#1", "doc": row["Acronym"], "text": definition},
    ]


def methodo_passages(path=NOTES_PATH):
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"\n## ", text)[1:]
    passages = []
    for k, section in enumerate(sections):
        title, _, body = section.partition("\n")
        passages.append({"id": f"METHODO#{k}", "doc": "METHODO",
                         "text": f"{title.strip()} : {' '.join(body.split())}"})
    return passages


def build_corpus():
    doc = load_signaldoc()
    passages = []
    for _, row in doc.iterrows():
        passages.extend(signal_passages(row))
    passages.extend(methodo_passages())
    return passages
