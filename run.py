"""Démonstration en ligne de commande (pratique pour la vidéo).

  python run.py --level 2 "Le momentum Mom12m rapporte-t-il moins depuis sa publication ?"
"""
import argparse

from alphaaudit.agent import ask_terminal
from alphaaudit.factory import build


def main():
    p = argparse.ArgumentParser()
    p.add_argument("question")
    p.add_argument("--level", type=int, default=2, choices=[0, 1, 2, 3])
    p.add_argument("--variant", default="hybrid", choices=["bm25", "dense", "hybrid", "controle"])
    args = p.parse_args()

    app, _ = build([args.level], args.variant)
    out = app.ask(args.question, args.level, confirm=ask_terminal)

    print(f"\n=== Niveau {args.level} ===\n{out['answer']}\n")
    if out["passages"]:
        print("Passages :")
        for i, p in enumerate(out["passages"], 1):
            print(f"  [{i}] {p['id']} : {p['text'][:110]}...")
    if out["tool_calls"]:
        print("Outils appelés :", " → ".join(out["tool_calls"]))
    print(f"Tokens : {out['tokens_in']} + {out['tokens_out']} | latence : {out['latency_s']} s | "
          f"appels LLM : {out['llm_calls']} | coût : {out['cost']:.4f} €")


if __name__ == "__main__":
    main()
