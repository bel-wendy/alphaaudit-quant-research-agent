"""Paramètres du projet. Tout se règle par variables d'environnement."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "results"

# Fichiers de données
SIGNALDOC_PATH = DATA_DIR / "SignalDoc.csv"          # documentation des signaux (GitHub, GPL-2.0)
NOTES_PATH = DATA_DIR / "notes_methodo.md"           # notes écrites par l'équipe
RETURNS_PATH = DATA_DIR / "returns_ls.csv"           # rendements long-short (scripts/download_data.py)
REGISTRY_PATH = RESULTS_DIR / "registre_conclusions.csv"

# LLM : n'importe quel serveur compatible OpenAI (Ollama par défaut, en local et gratuit)
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:11434/v1")
LLM_API_KEY = os.getenv("LLM_API_KEY", "ollama")
LLM_MODEL = os.getenv("LLM_MODEL", "alphaaudit-qwen2.5-7b")  # qwen2.5:7b + contexte de 8 192 tokens (Modelfile)
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.2"))
LLM_SEED = int(os.getenv("LLM_SEED", "42"))

# Coût en euros pour 1 000 tokens (0 avec Ollama ; à renseigner si vous payez une API)
PRICE_IN_PER_1K = float(os.getenv("PRICE_IN_PER_1K", "0"))
PRICE_OUT_PER_1K = float(os.getenv("PRICE_OUT_PER_1K", "0"))

# Recherche
EMBED_MODEL = os.getenv("EMBED_MODEL", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")
TOP_K = 5
RRF_K = 60

# Agent
MAX_AGENT_STEPS = 8
