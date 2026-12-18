"""Outils de l'agent (niveau 2 et 3). Chaque outil renvoie du texte JSON lisible par le LLM."""
import csv
import difflib
import json
from datetime import datetime

from . import finance
from .config import REGISTRY_PATH

IRREVERSIBLE = {"enregistrer_conclusion"}

SCHEMAS = [
    {"type": "function", "function": {
        "name": "rechercher_documents",
        "description": "Cherche dans la documentation des signaux (article d'origine, année, revue, période "
                       "étudiée, résultat publié, définition) et dans les notes méthodologiques. "
                       "Renvoie des passages numérotés à citer sous la forme [n].",
        "parameters": {"type": "object", "properties": {
            "requete": {"type": "string", "description": "Ce que l'on cherche, en français ou en anglais."}},
            "required": ["requete"]}}},
    {"type": "function", "function": {
        "name": "statistiques_signal",
        "description": "Calcule sur les rendements réels du portefeuille long-short d'un signal : rendement "
                       "moyen mensuel (%), t-stat, p-valeur, Sharpe annualisé, perte maximale. Période optionnelle.",
        "parameters": {"type": "object", "properties": {
            "signal": {"type": "string", "description": "Acronyme du signal, ex. Mom12m."},
            "annee_debut": {"type": "integer", "description": "Première année incluse (optionnel)."},
            "annee_fin": {"type": "integer", "description": "Dernière année incluse (optionnel)."}},
            "required": ["signal"]}}},
    {"type": "function", "function": {
        "name": "avant_apres_publication",
        "description": "Compare les rendements d'un signal sur la période de l'article, entre la fin de "
                       "l'échantillon et la publication, et après publication (méthode McLean et Pontiff). "
                       "Donne la baisse après publication en %.",
        "parameters": {"type": "object", "properties": {
            "signal": {"type": "string", "description": "Acronyme du signal."}},
            "required": ["signal"]}}},
    {"type": "function", "function": {
        "name": "test_multiple",
        "description": "Teste plusieurs signaux à la fois et applique la correction de Holm (tests multiples). "
                       "Indique lesquels restent significatifs.",
        "parameters": {"type": "object", "properties": {
            "signaux": {"type": "array", "items": {"type": "string"}},
            "annee_debut": {"type": "integer"},
            "annee_fin": {"type": "integer"},
            "alpha": {"type": "number", "description": "Seuil, 0.05 par défaut."}},
            "required": ["signaux"]}}},
    {"type": "function", "function": {
        "name": "enregistrer_conclusion",
        "description": "ACTION IRRÉVERSIBLE : ajoute une conclusion dans le registre de recherche partagé. "
                       "L'utilisateur doit confirmer.",
        "parameters": {"type": "object", "properties": {
            "signal": {"type": "string"},
            "verdict": {"type": "string", "description": "Ex. 'robuste', 'affaibli', 'non répliqué'."},
            "justification": {"type": "string"}},
            "required": ["signal", "verdict", "justification"]}}},
]

TOOL_NAMES = {s["function"]["name"] for s in SCHEMAS}


class ToolBox:
    def __init__(self, retriever, returns, signaldoc, registry_path=REGISTRY_PATH):
        self.retriever = retriever
        self.returns = returns
        self.signaldoc = signaldoc
        self.registry_path = registry_path
        self.reset()

    def reset(self):
        """À appeler avant chaque question : remet à zéro la numérotation et la trace."""
        self.passages = []        # passages déjà montrés, dans l'ordre de leur numéro
        self.retrieved_docs = []  # identifiants des documents trouvés (pour Recall@k)
        self.outputs = []         # résultats des outils de calcul (les passages sont déjà dans self.passages)

    # ----- utilitaires -----
    def _signal(self, name):
        lookup = {s.lower(): s for s in self.returns}
        if name and name.lower() in lookup:
            return lookup[name.lower()], None
        close = difflib.get_close_matches(name or "", list(self.returns), n=5, cutoff=0.5)
        return None, {"erreur": f"Signal inconnu : {name}.", "signaux_proches": close}

    # ----- outils -----
    def rechercher_documents(self, requete):
        found = self.retriever.search(requete)
        lines = []
        for p in found:
            if p["id"] not in [q["id"] for q in self.passages]:
                self.passages.append(p)
            n = [q["id"] for q in self.passages].index(p["id"]) + 1
            lines.append(f"[{n}] {p['text']}")
            self.retrieved_docs.append(p["doc"])
        return "\n".join(lines) if lines else "Aucun passage trouvé."

    def statistiques_signal(self, signal, annee_debut=None, annee_fin=None):
        name, err = self._signal(signal)
        if err:
            return err
        series = finance.filter_years(self.returns[name], annee_debut, annee_fin)
        return {"signal": name, **finance.stats(series)}

    def avant_apres_publication(self, signal):
        name, err = self._signal(signal)
        if err:
            return err
        if name not in self.signaldoc.index:
            return {"erreur": f"Pas de documentation pour {name}."}
        row = self.signaldoc.loc[name]
        return {"signal": name, **finance.pre_post_publication(
            self.returns[name], int(row["SampleStartYear"]), int(row["SampleEndYear"]), int(row["Year"]))}

    def test_multiple(self, signaux, annee_debut=None, annee_fin=None, alpha=0.05):
        pvals, tstats, errors = {}, {}, []
        for s in signaux:
            name, err = self._signal(s)
            if err:
                errors.append(err)
                continue
            st = finance.stats(finance.filter_years(self.returns[name], annee_debut, annee_fin))
            if "t_stat" in st:
                pvals[name], tstats[name] = st["p_valeur"], st["t_stat"]
        adjusted = finance.holm(pvals, alpha)
        result = {"alpha": alpha, "nombre_de_tests": len(pvals), "resultats": [
            {"signal": s, "t_stat": tstats[s], "p_valeur": pvals[s], "p_ajustee_holm": adjusted[s][0],
             "significatif_apres_holm": adjusted[s][1], "t_superieur_a_3": abs(tstats[s]) > 3}
            for s in pvals]}
        result["nombre_significatifs_apres_holm"] = sum(v[1] for v in adjusted.values())
        if errors:
            result["erreurs"] = errors
        return result

    def enregistrer_conclusion(self, signal, verdict, justification):
        self.registry_path.parent.mkdir(exist_ok=True)
        new = not self.registry_path.exists()
        with open(self.registry_path, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["date", "signal", "verdict", "justification"])
            w.writerow([datetime.now().isoformat(timespec="seconds"), signal, verdict, justification])
        return {"statut": "conclusion enregistrée", "signal": signal, "verdict": verdict}

    # ----- point d'entrée unique -----
    def execute(self, name, args):
        try:
            if name not in TOOL_NAMES:
                raise ValueError(f"outil inconnu {name}")
            result = getattr(self, name)(**args)
        except Exception as e:  # l'agent voit l'erreur et peut corriger son appel
            result = {"erreur": f"{type(e).__name__} : {e}"}
        text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
        if name != "rechercher_documents":
            self.outputs.append(text)
        return text
