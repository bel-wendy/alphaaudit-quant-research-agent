"""Assemble les briques (corpus, recherche, données, outils, LLM) pour un niveau donné."""
from .config import RETURNS_PATH
from .corpus import build_corpus, load_signaldoc
from .finance import load_returns
from .llm import LLM
from .pipeline import AlphaAudit
from .retrieval import Retriever
from .tools import ToolBox


def build(levels, variant="hybrid", llm=None, embedder=None, returns=None):
    """Ne charge que ce qui est utile : le niveau 0 n'a besoin ni du corpus ni des données."""
    check = variant == "controle"           # variante du niveau 2 : même recherche hybride, un contrôle en plus
    mode = "hybrid" if check else variant
    llm = llm or LLM()
    retriever = toolbox = None
    signaldoc = load_signaldoc()
    if any(lv >= 1 for lv in levels):
        retriever = Retriever(build_corpus(), mode=mode, embedder=embedder)
    if any(lv >= 2 for lv in levels):
        if returns is None:
            if not RETURNS_PATH.exists():
                raise SystemExit("Données absentes : lancez d'abord  python scripts/download_data.py")
            returns = load_returns()
        toolbox = ToolBox(retriever, returns, signaldoc)
    return AlphaAudit(llm, retriever, toolbox, check_clarification=check), signaldoc
