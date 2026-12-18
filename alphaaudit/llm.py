"""Petit client LLM compatible OpenAI (Ollama, Groq, Mistral, OpenAI...) qui compte tokens et latence."""
import time

from . import config

MAX_ATTEMPTS = 6       # une coupure passagère du serveur ne doit pas arrêter un run de plusieurs heures
RETRY_WAIT_S = 10


class LLM:
    def __init__(self, client=None, model=None, temperature=None, seed=None):
        if client is None:
            from openai import OpenAI
            client = OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY, max_retries=0)
        self.client = client
        self.model = model or config.LLM_MODEL
        self.temperature = config.LLM_TEMPERATURE if temperature is None else temperature
        self.seed = config.LLM_SEED if seed is None else seed
        self.reset_counters()

    def reset_counters(self):
        self.tokens_in = 0
        self.tokens_out = 0
        self.latency = 0.0
        self.calls = 0

    def chat(self, messages, tools=None):
        kwargs = {"model": self.model, "messages": messages, "temperature": self.temperature,
                  "seed": self.seed}
        if tools:
            kwargs["tools"] = tools
        response, seconds = self._create_with_retry(kwargs)
        self.latency += seconds
        self.calls += 1
        if getattr(response, "usage", None):
            self.tokens_in += response.usage.prompt_tokens or 0
            self.tokens_out += response.usage.completion_tokens or 0
        return response.choices[0].message

    def _create_with_retry(self, kwargs):
        """Renvoie (réponse, durée de l'essai réussi). Les essais ratés et l'attente ne comptent pas
        dans la latence, pour ne pas fausser la mesure."""
        for attempt in range(1, MAX_ATTEMPTS + 1):
            start = time.time()
            try:
                return self.client.chat.completions.create(**kwargs), time.time() - start
            except Exception as e:
                if type(e).__name__ not in ("APIConnectionError", "APITimeoutError", "InternalServerError"):
                    raise
                print(f"  LLM indisponible ({type(e).__name__}), essai {attempt}/{MAX_ATTEMPTS}")
                if attempt < MAX_ATTEMPTS:
                    time.sleep(RETRY_WAIT_S)
        raise SystemExit(f"Le serveur LLM ne répond pas ({config.LLM_BASE_URL}). Lancez Ollama, puis relancez "
                         "avec --resume <run_id>.")

    def cost(self):
        return (self.tokens_in * config.PRICE_IN_PER_1K + self.tokens_out * config.PRICE_OUT_PER_1K) / 1000
