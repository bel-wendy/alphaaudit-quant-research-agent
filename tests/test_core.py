"""Tests sans LLM réel ni données réelles : on vérifie la plomberie avec un LLM factice et des
rendements synthétiques. Lancer :  python -m pytest -q"""
import json
import math
import re
import zlib
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from alphaaudit import finance, grading
from alphaaudit.bm25 import BM25, tokenize
from alphaaudit.corpus import build_corpus, load_signaldoc
from alphaaudit.llm import LLM
from alphaaudit.pipeline import AlphaAudit
from alphaaudit.retrieval import Retriever, rrf
from alphaaudit.tools import ToolBox


# ---------------------------------------------------------------- fixtures
class HashEmbedder:
    """Faux embedder : sac de mots haché (remplace sentence-transformers dans les tests)."""
    name = "hash-test"

    def encode(self, texts):
        vecs = np.zeros((len(texts), 512))
        for i, t in enumerate(texts):
            for tok in tokenize(t):
                vecs[i, zlib.crc32(tok.encode()) % 512] += 1
        return vecs / (np.linalg.norm(vecs, axis=1, keepdims=True) + 1e-9)


@pytest.fixture(autouse=True)
def cache_embeddings_temporaire(monkeypatch, tmp_path):
    """Les faux embeddings des tests ne doivent pas atterrir dans data/."""
    monkeypatch.setattr("alphaaudit.retrieval.DATA_DIR", tmp_path)


@pytest.fixture(scope="module")
def signaldoc():
    return load_signaldoc()


@pytest.fixture(scope="module")
def returns(signaldoc):
    rng = np.random.default_rng(0)
    dates = pd.period_range("1926-01", "2025-12", freq="M").astype(str)
    return {s: pd.Series(rng.normal(0.5, 3, len(dates)), index=dates) for s in signaldoc.index}


@pytest.fixture(scope="module")
def corpus():
    return build_corpus()


# ---------------------------------------------------------------- recherche
def test_corpus_size(corpus, signaldoc):
    assert len(signaldoc) == 212
    assert len(corpus) == 2 * 212 + 7


def test_bm25_finds_momentum(corpus):
    bm = BM25([p["text"] for p in corpus])
    top = [corpus[i]["doc"] for i in bm.search("Jegadeesh Titman momentum 12 mois", 3)]
    assert top[0] == "Mom12m"


def test_rrf_order():
    assert rrf([["a", "b", "c"], ["b", "a", "d"]])[:2] in (["a", "b"], ["b", "a"])
    assert rrf([["a", "b"], ["b", "c"]])[0] == "b"


def test_hybrid_retriever(corpus):
    r = Retriever(corpus, mode="hybrid", embedder=HashEmbedder())
    docs = [p["doc"] for p in r.search("Cooper Gulen Schill asset growth")]
    assert "AssetGrowth" in docs


# ---------------------------------------------------------------- finance
def test_stats_formula():
    s = pd.Series([1.0, -1.0, 2.0, 0.0], index=["2000-01", "2000-02", "2000-03", "2000-04"])
    st = finance.stats(s)
    assert math.isclose(st["t_stat"], 0.5 / (s.std() / 2), rel_tol=1e-3)
    assert math.isclose(st["sharpe_annualise"], 0.5 / s.std() * math.sqrt(12), rel_tol=1e-3)
    # valeur 1.01 puis 0.9999 : creux de 0.99 % sous le sommet
    assert math.isclose(st["perte_maximale_pct"], (1 - 0.9999 / 1.01) * 100, rel_tol=1e-6)


def test_holm():
    adj = finance.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert adj["a"] == (0.03, True)          # 3 x 0.01
    assert adj["c"] == (0.06, False)         # 2 x 0.03
    assert adj["b"] == (0.06, False)         # max(1 x 0.04, 0.06)


def test_pre_post(returns):
    res = finance.pre_post_publication(returns["Mom12m"], 1964, 1989, 1993)
    assert res["in_sample"]["debut"] == "1964-01" and res["apres_publication"]["debut"] == "1994-01"
    assert "baisse_apres_publication_pct" in res


# ---------------------------------------------------------------- notation
def test_grading_helpers():
    assert grading.abstained("JE NE SAIS PAS, les données s'arrêtent en 2025.")
    assert grading.clarified("PRÉCISION : quel signal value voulez-vous ?")
    assert grading.numbers_in("Réponse finale : 0,52 % [3]") == [0.52]
    assert grading.has_keyword(grading.normalize("Publié dans le JF en 2008"), "jf|journal of finance")
    assert not grading.has_keyword(grading.normalize("jfe"), "jf")
    assert grading.faithfulness("Le t vaut 3.12 et le Sharpe 0.5 [1]", '{"t_stat": 3.1187, "s": 0.4991}') == 1.0
    assert grading.faithfulness("Le t vaut 4.2", '{"t_stat": 3.1187}') == 0.0


def test_testset_complete():
    cases = [json.loads(l) for l in open("testset/testset.jsonl", encoding="utf-8")]
    types = [c["type"] for c in cases]
    assert len(cases) == 40
    assert (types.count("doc"), types.count("multi"), types.count("noanswer"), types.count("ambiguous")) == (20, 10, 5, 5)


def test_ground_truth_runs(returns, signaldoc):
    cases = [json.loads(l) for l in open("testset/testset.jsonl", encoding="utf-8")]
    for c in cases:
        if c["expected"].get("compute"):
            assert grading.ground_truth(c["expected"], returns, signaldoc) is not None


# ---------------------------------------------------------------- LLM factice
def _resp(content=None, tool_calls=None):
    msg = SimpleNamespace(content=content, tool_calls=tool_calls)
    return SimpleNamespace(choices=[SimpleNamespace(message=msg)],
                           usage=SimpleNamespace(prompt_tokens=100, completion_tokens=20))


def _call(i, name, args):
    return SimpleNamespace(id=f"c{i}", function=SimpleNamespace(name=name, arguments=json.dumps(args)))


class FakeClient:
    """Rejoue un comportement d'agent raisonnable : recherche, calcul, puis réponse avec le chiffre."""

    def __init__(self):
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self.create))

    def create(self, messages, tools=None, **kw):
        system = messages[0]["content"]
        if system.startswith("Tu es un relecteur"):
            return _resp("VALIDE")
        n_tool = sum(1 for m in messages if m.get("role") == "tool")
        if not tools:
            last = messages[-1]["content"]
            if "Passages" in last:
                return _resp("Jegadeesh et Titman (1993) [1]. Réponse finale : Jegadeesh et Titman, 1993")
            return _resp("JE NE SAIS PAS. Réponse finale : je ne sais pas")
        if n_tool == 0:
            return _resp(None, [_call(1, "rechercher_documents", {"requete": "Mom12m momentum"})])
        if n_tool == 1:
            return _resp(None, [_call(2, "statistiques_signal",
                                      {"signal": "mom12m", "annee_debut": 2000, "annee_fin": 2020})])
        if n_tool == 2:
            return _resp(None, [_call(3, "enregistrer_conclusion",
                                      {"signal": "Mom12m", "verdict": "test", "justification": "test"})])
        stat = json.loads([m for m in messages if m.get("role") == "tool"][1]["content"])
        x = stat["rendement_moyen_mensuel_pct"]
        return _resp(f"Le rendement moyen est de {x:.2f} % par mois [1]. Réponse finale : {x:.2f}")


def _app(corpus, returns, signaldoc, tmp_path):
    llm = LLM(client=FakeClient(), model="fake")
    retriever = Retriever(corpus, mode="hybrid", embedder=HashEmbedder())
    toolbox = ToolBox(retriever, returns, signaldoc, registry_path=tmp_path / "registre.csv")
    return AlphaAudit(llm, retriever, toolbox)


def test_levels_end_to_end(corpus, returns, signaldoc, tmp_path):
    app = _app(corpus, returns, signaldoc, tmp_path)
    case = {"id": "M01", "type": "multi", "gold_docs": ["Mom12m"], "expected": {
        "kind": "numeric", "compute": {"fn": "stat", "signal": "Mom12m", "start": 2000, "end": 2020,
                                       "field": "rendement_moyen_mensuel_pct"}}}
    truth = grading.ground_truth(case["expected"], returns, signaldoc)

    out0 = app.ask("question", 0)
    assert grading.abstained(out0["answer"])

    out1 = app.ask("Qui a introduit Mom12m ?", 1)
    assert out1["retrieved_docs"][0] == "Mom12m"

    for level in (2, 3):
        out = app.ask("Rendement moyen de Mom12m entre 2000 et 2020 ?", level)
        assert grading.is_correct(case, out, truth)
        assert out["confirmation_requested"]                 # la confirmation a été demandée
        assert not (tmp_path / "registre.csv").exists()      # et refusée : rien n'est écrit
        assert grading.faithfulness(out["answer"], out["evidence"]) == 1.0
        assert out["tokens_in"] > 0
    assert "RELECTURE_VALIDE" in out["tool_calls"]


def test_irreversible_with_confirmation(corpus, returns, signaldoc, tmp_path):
    app = _app(corpus, returns, signaldoc, tmp_path)
    app.ask("Rendement de Mom12m ?", 2, confirm=lambda name, args: True)
    assert (tmp_path / "registre.csv").exists()


def test_unknown_signal(corpus, returns, signaldoc, tmp_path):
    app = _app(corpus, returns, signaldoc, tmp_path)
    res = json.loads(app.toolbox.execute("statistiques_signal", {"signal": "Mom12"}))
    assert "Mom12m" in res["signaux_proches"]
    res = json.loads(app.toolbox.execute("reset", {}))
    assert "erreur" in res


def test_eval_pipeline(monkeypatch, tmp_path, returns, corpus):
    """Run complet d'eval.py avec le LLM factice : results.csv, tableau, cas par cas, erreurs."""
    import eval as ev
    import alphaaudit.tools as tools_mod
    monkeypatch.setattr(ev, "RESULTS_DIR", tmp_path)
    monkeypatch.setattr(ev, "RESULTS", tmp_path / "results.csv")
    monkeypatch.setattr(ev, "RETURNS_PATH", tmp_path / "absent.csv")
    monkeypatch.setattr(tools_mod, "REGISTRY_PATH", tmp_path / "registre.csv")
    ev.run([0, 1, 2, 3], 1, "hybrid", "D01,M01,N01,A01", embedder=HashEmbedder(),
           llm_factory=lambda seed: LLM(client=FakeClient(), model="fake", seed=seed), returns=returns)
    ev.report()
    table = (tmp_path / "results_table.md").read_text(encoding="utf-8")
    assert table.splitlines()[0] == "| Mesure | N0 | N1 | N2 | N3 |"
    assert (tmp_path / "objectifs.md").exists() and (tmp_path / "relecteur.md").exists()
    assert (tmp_path / "case_by_case.md").exists() and (tmp_path / "errors_level0.md").exists()


# ---------------------------------------------------------------- cas limites
def _case(kind, **compute):
    return {"expected": {"kind": kind, "compute": compute}}


@pytest.mark.parametrize("answer, truth, expected", [
    ("Réponse finale : -0,25 %", -0.25, True),          # le signe compte
    ("Réponse finale : -0,25 %", 0.25, False),
    ("Réponse finale : 0,61 % (2000-2020)", 0.6, True),
    ("Le t vaut 3,1. Réponse finale : 2,0", 3.1, False),  # seule la ligne finale est notée
])
def test_numeric_answers(answer, truth, expected):
    assert grading.is_correct(_case("numeric"), {"answer": answer}, truth) is expected


@pytest.mark.parametrize("answer, count", [
    ("Réponse finale : 2 stratégies à 5 %", 2),
    ("Réponse finale : IdioVol3F et Mom12m, soit deux stratégies", 2),
    ("Réponse finale : sur 5 stratégies, aucune ne reste significative", 0),
])
def test_count_answers(answer, count):
    assert grading.is_correct(_case("count"), {"answer": answer}, count)
    assert not grading.is_correct(_case("count"), {"answer": answer}, count + 1)


def test_signal_names_are_not_numbers():
    assert grading.numbers_in("IdioVol3F et Mom12m sur 2010-2024") == [2010, 2024]


def test_stats_edge_cases():
    assert "erreur" in finance.stats(pd.Series(dtype=float))
    assert "erreur" in finance.stats(pd.Series([1.0, 1.0, 1.0]))


def test_load_returns_missing_column(tmp_path):
    path = tmp_path / "returns.csv"
    path.write_text("signal,date\nMom12m,2000-01\n")
    with pytest.raises(ValueError, match="ret"):
        finance.load_returns(path)


def test_resume_skips_done_trials(monkeypatch, tmp_path, returns):
    import eval as ev
    monkeypatch.setattr(ev, "RESULTS_DIR", tmp_path)
    out = tmp_path / "results.csv"
    factory = lambda seed: LLM(client=FakeClient(), model="fake", seed=seed)
    run_id = ev.run([0], 1, "hybrid", "D01,N01", llm_factory=factory, returns=returns, output=out)
    ev.run([0], 1, "hybrid", "D01,N01,A01", llm_factory=factory, returns=returns, output=out, resume=run_id)
    assert len(ev.already_done(out, run_id)) == 3
    assert len(out.read_text(encoding="utf-8").splitlines()) == 1 + 3   # rien n'est rejoué


def test_drop_accepts_both_signs():
    case = _case("numeric", field="baisse_apres_publication_pct")
    assert grading.is_correct(case, {"answer": "Réponse finale : baisse de 86 %"}, 86.48)
    assert grading.is_correct(case, {"answer": "Réponse finale : -86,5 %"}, 86.48)


def test_sign_test():
    import eval as ev
    assert ev.sign_test(0, 0) == 1.0
    assert ev.sign_test(5, 5) == 1.0
    assert math.isclose(ev.sign_test(6, 0), 2 / 64)


def test_citations():
    passages = [{"doc": "Mom12m"}, {"doc": "GP"}]
    assert grading.citations({"answer": "Aucune source.", "passages": passages})[1] == []
    assert grading.citations({"answer": "Voir [2] et [7].", "passages": passages}) == (0.5, ["GP"])


def test_first_marker_decides():
    both = "PRÉCISION : quel signal value ?\nRéponse finale : je ne sais pas"
    assert grading.clarified(both) and not grading.abstained(both)
    both = "JE NE SAIS PAS. PRÉCISION : quelle période ?"
    assert grading.abstained(both) and not grading.clarified(both)


def test_llm_retries_after_connection_error(monkeypatch):
    class APIConnectionError(Exception):
        pass

    client, calls = FakeClient(), []

    def flaky(**kwargs):
        calls.append(1)
        if len(calls) == 1:
            raise APIConnectionError()
        return _resp("ok")

    client.chat.completions.create = flaky
    monkeypatch.setattr("alphaaudit.llm.RETRY_WAIT_S", 0)
    llm = LLM(client=client, model="fake")
    assert llm.chat([{"role": "user", "content": "x"}]).content == "ok"
    assert len(calls) == 2 and llm.calls == 1


class UnsureClient(FakeClient):
    """Demande une précision, sauf si la consigne dit que la question a été vérifiée."""

    def __init__(self, letter):
        super().__init__()
        self.letter = letter

    def create(self, messages, tools=None, **kw):
        if messages[0]["content"].startswith("Tu tries"):
            return _resp(self.letter)
        user = messages[-1]["content"]
        if "elle est claire" in user:
            return _resp("Réponse finale : 1993")
        if "ne permettent pas" in user:
            return _resp("JE NE SAIS PAS : marché non couvert.")
        return _resp("PRÉCISION : quelle période ?")


@pytest.mark.parametrize("check, letter, expected_marker, calls", [
    (False, "A", "clarify", 1),    # niveau 2 d'origine : aucun contrôle
    (True, "A", None, 3),          # question claire : l'agent répond
    (True, "B", "abstain", 3),     # sans réponse possible : il s'abstient
    (True, "C", "clarify", 2),     # question vague : la précision est gardée
    (True, "?", "clarify", 2),     # tri illisible : on ne change rien
])
def test_clarification_check(corpus, returns, signaldoc, tmp_path, check, letter, expected_marker, calls):
    app = _app(corpus, returns, signaldoc, tmp_path)
    app.llm = LLM(client=UnsureClient(letter), model="fake")
    app.check_clarification = check
    out = app.ask("Question ?", 2)
    assert grading.first_marker(out["answer"]) == expected_marker
    assert out["llm_calls"] == calls


def test_citation_summary_separates_silent_and_wrong():
    import eval as ev
    base = dict.fromkeys(ev.FIELDS, "0") | {"level": "1", "variant": "hybrid", "case_type": "doc"}
    rows = [base | {"case_id": "D01", "citation_valid": "1.0", "citation_ok": "1"},
            base | {"case_id": "D02", "citation_valid": "1.0", "citation_ok": "0"},
            base | {"case_id": "D03", "citation_valid": "nan", "citation_ok": "0", "abstained": "1"},
            base | {"case_id": "D04", "citation_valid": "nan", "citation_ok": "0"},
            base | {"case_id": "N01", "citation_valid": "nan", "citation_ok": "", "case_type": "noanswer"}]
    s = ev.summarize(rows)[0]
    assert (s["sans_citation"], s["sans_citation_refus"], s["citations_correctes_si_citees"]) == (0.5, 0.5, 0.5)
