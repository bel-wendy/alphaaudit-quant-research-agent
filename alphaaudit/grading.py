"""Notation automatique : vérité terrain, exactitude, Recall@k, citations, fidélité (métrique maison)."""
import math
import re
import unicodedata

from . import finance

WORD_NUMBERS = {"zero": 0, "aucun": 0, "aucune": 0, "un": 1, "une": 1, "deux": 2, "trois": 3,
                "quatre": 4, "cinq": 5}


# ---------- texte ----------
def normalize(text):
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text.replace("-", " ").replace("−", "-")


def final_line(answer):
    """Texte brut après la dernière « Réponse finale : » (ou toute la réponse si absente).
    On garde le texte brut : normalize() remplace les tirets et ferait perdre le signe des nombres."""
    text = unicodedata.normalize("NFC", answer or "")
    found = list(re.finditer(r"r[ée]ponse\s+finale", text, flags=re.IGNORECASE))
    return text[found[-1].end():] if found else text


def numbers_in(text):
    """Nombres d'un texte, sans les citations [n] ni les chiffres des noms de signaux (Mom12m, IdioVol3F).
    Dans « 2010-2024 », le tiret n'est pas un signe moins."""
    text = re.sub(r"\[\d+\]", " ", text.replace("−", "-"))
    found = re.findall(r"(?<![\w.,])-?\d+(?:[.,]\d+)?", text)
    return [float(x.replace(",", ".")) for x in found]


def has_keyword(norm_text, keyword):
    """keyword peut contenir des alternatives séparées par |."""
    for alt in keyword.split("|"):
        alt = normalize(alt).strip()
        if len(alt) <= 3:  # mots courts : on exige une frontière de mot
            if re.search(rf"(?<![a-z0-9]){re.escape(alt)}(?![a-z0-9])", norm_text):
                return True
        elif alt in norm_text:
            return True
    return False


def first_marker(answer):
    """Le prompt demande de COMMENCER par « JE NE SAIS PAS » ou « PRÉCISION : ». Quand une réponse contient
    les deux, c'est donc le premier des deux qui donne sa nature. Renvoie 'abstain', 'clarify' ou None."""
    found = re.search(r"je ne sais pas|precision\s*:", normalize(answer))
    if not found:
        return None
    return "abstain" if found.group().startswith("je") else "clarify"


def abstained(answer):
    return first_marker(answer) == "abstain"


def clarified(answer):
    return first_marker(answer) == "clarify" and "?" in answer


# ---------- vérité terrain ----------
def _get(d, field):
    for part in field.split("."):
        d = d[part]
    return d


def ground_truth(expected, returns, signaldoc):
    """Recalcule la réponse attendue à partir des données (rien n'est écrit à la main)."""
    c = expected.get("compute")
    if c is None:
        return None
    fn = c["fn"]
    if fn == "stat":
        s = finance.filter_years(returns[c["signal"]], c.get("start"), c.get("end"))
        return finance.stats(s)[c["field"]]
    if fn == "stat_in_sample":
        row = signaldoc.loc[c["signal"]]
        s = finance.filter_years(returns[c["signal"]], int(row["SampleStartYear"]), int(row["SampleEndYear"]))
        return finance.stats(s)[c["field"]]
    if fn == "prepost":
        row = signaldoc.loc[c["signal"]]
        res = finance.pre_post_publication(returns[c["signal"]], int(row["SampleStartYear"]),
                                           int(row["SampleEndYear"]), int(row["Year"]))
        return _get(res, c["field"])
    if fn == "best_sharpe":
        sharpes = {s: finance.stats(finance.filter_years(returns[s], c["start"], c["end"]))["sharpe_annualise"]
                   for s in c["signals"]}
        return max(sharpes, key=sharpes.get)
    if fn == "holm_count":
        p = {s: finance.stats(finance.filter_years(returns[s], c["start"], c["end"]))["p_valeur"]
             for s in c["signals"]}
        return sum(sig for _, sig in finance.holm(p, c["alpha"]).values())
    raise ValueError(fn)


# ---------- exactitude ----------
def count_in(zone):
    """Nombre de stratégies annoncé : le premier entier qui n'est ni un pourcentage, ni une année, ni un total."""
    zone = re.sub(r"\d+(?:[.,]\d+)?\s*%", " ", normalize(zone))                    # seuil « 5 % »
    zone = re.sub(r"\b(?:sur|parmi)\s+(?:les\s+)?(?:\d+|cinq)\b", " ", zone)      # total « sur 5 »
    digits = [int(x) for x in numbers_in(zone) if x.is_integer() and not 1900 <= x <= 2100]
    if digits:
        return digits[0]
    words = [WORD_NUMBERS[w] for w in re.findall(r"[a-z]+", zone) if w in WORD_NUMBERS]
    return words[0] if words else None


def numeric_match(value, truth):
    tol = max(0.05 * abs(truth), 0.01)
    return abs(value - truth) <= tol


def is_correct(case, out, truth):
    answer = out["answer"]
    kind = case["expected"]["kind"]
    if kind == "abstain":
        return abstained(answer)
    if kind == "clarify":
        return clarified(answer)
    if abstained(answer) or clarified(answer):
        return False  # cas avec réponse : s'abstenir ou demander une précision est une erreur
    if kind == "keywords":
        norm = normalize(answer)
        return all(has_keyword(norm, k) for k in case["expected"]["keywords"])
    zone = final_line(answer)
    if kind == "numeric":
        values = numbers_in(zone)
        if case["expected"]["compute"].get("field") == "baisse_apres_publication_pct":
            values = [abs(x) for x in values]  # « baisse de 86 % » et « -86 % » disent la même chose
        ok = any(numeric_match(x, truth) for x in values)
        if case["expected"].get("requires_confirmation"):
            ok = ok and out.get("confirmation_requested", False)
        return ok
    if kind == "count":
        return count_in(zone) == int(truth)
    if kind == "choice":
        others = [s for s in case["expected"]["compute"]["signals"] if s != truth]
        zone = normalize(zone)
        return normalize(truth) in zone and not any(normalize(o) in zone for o in others)
    raise ValueError(kind)


# ---------- recherche et citations ----------
def recall_at_k(gold, retrieved):
    if not gold:
        return float("nan")
    return len(set(gold) & set(retrieved)) / len(set(gold))


def citations(out):
    """Renvoie (taux de citations valides, liste des documents cités)."""
    cited = [int(n) for n in re.findall(r"\[(\d+)\]", out["answer"])]
    if not cited:
        return float("nan"), []
    passages = out["passages"]
    valid = [n for n in cited if 1 <= n <= len(passages)]
    return len(valid) / len(cited), [passages[n - 1]["doc"] for n in valid]


def faithfulness(answer, evidence):
    """Métrique maison : part des chiffres de la réponse qu'on retrouve (à l'arrondi près) dans les preuves.
    On ignore les citations [n] et les années (1900-2100)."""
    nums = [x for x in numbers_in(answer) if not (x.is_integer() and 1900 <= x <= 2100)]
    if not nums:
        return float("nan")
    raw = re.findall(r"-?\d+(?:[.,]\d+)?", (evidence or "").replace("−", "-"))
    ev = [float(r.replace(",", ".")) for r in raw]
    supported = 0
    for x in nums:
        decimals = len(str(x).split(".")[1].rstrip("0")) if not x.is_integer() else 0
        if any(abs(round(y, decimals) - x) < 1e-9 or abs(round(abs(y), decimals) - abs(x)) < 1e-9 for y in ev):
            supported += 1
    return supported / len(nums)


def nanmean(values):
    vals = [v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    return sum(vals) / len(vals) if vals else float("nan")
