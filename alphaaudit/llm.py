"""Petit client LLM compatible OpenAI (Ollama, Groq, Mistral, OpenAI...) qui compte tokens et latence."""
import time

from . import config


class LLM:
    def __init__(self, client=None, model=None, temperature=None, seed=None):
        if client is None:
            from openai import OpenAI
            client = OpenAI(base_url=config.LLM_BASE_URL, api_key=config.LLM_API_KEY)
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
        start = time.time()
        try:
            response = self.client.chat.completions.create(**kwargs)
        except Exception as e:
            if type(e).__name__ == "APIConnectionError":
                raise SystemExit(f"Le serveur LLM ne répond pas ({config.LLM_BASE_URL}). Lancez Ollama, puis réessayez.")
            raise
        self.latency += time.time() - start
        self.calls += 1
        if getattr(response, "usage", None):
            self.tokens_in += response.usage.prompt_tokens or 0
            self.tokens_out += response.usage.completion_tokens or 0
        return response.choices[0].message

    def cost(self):
        return (self.tokens_in * config.PRICE_IN_PER_1K + self.tokens_out * config.PRICE_OUT_PER_1K) / 1000
