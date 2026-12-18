"""Boucle d'agent écrite à la main (composant sans framework).

À chaque étape : le LLM répond soit par du texte (réponse finale), soit par des appels d'outils.
On exécute les outils, on renvoie leurs résultats, et on recommence, au plus MAX_AGENT_STEPS fois.
Avant un outil irréversible, on demande confirmation à l'utilisateur via la fonction `confirm`.
"""
import json

from .config import MAX_AGENT_STEPS
from .tools import IRREVERSIBLE, SCHEMAS


def deny(name, args):
    """Confirmation par défaut en évaluation automatique : on refuse (choix prudent)."""
    return False


def ask_terminal(name, args):
    """Confirmation interactive dans le terminal."""
    print(f"\n[CONFIRMATION] L'agent veut exécuter {name} avec {args}")
    return input("Confirmer ? (oui/non) ").strip().lower() in ("oui", "o", "yes", "y")


def run_agent(llm, toolbox, messages, confirm=deny, max_steps=MAX_AGENT_STEPS):
    trace = []  # liste des appels : {"outil", "arguments", "resultat"}
    for _ in range(max_steps):
        msg = llm.chat(messages, tools=SCHEMAS)
        tool_calls = getattr(msg, "tool_calls", None) or []
        if not tool_calls:
            return (msg.content or "").strip(), trace

        # On garde la demande d'outils dans l'historique
        messages.append({"role": "assistant", "content": msg.content or "", "tool_calls": [
            {"id": c.id, "type": "function",
             "function": {"name": c.function.name, "arguments": c.function.arguments}}
            for c in tool_calls]})

        for call in tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            if name in IRREVERSIBLE:
                trace.append({"outil": "CONFIRMATION_DEMANDEE", "arguments": args, "resultat": ""})
                if not confirm(name, args):
                    result = "Action annulée : l'utilisateur n'a pas confirmé. Ne réessaie pas."
                else:
                    result = toolbox.execute(name, args)
            else:
                result = toolbox.execute(name, args)
            trace.append({"outil": name, "arguments": args, "resultat": result})
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    # Trop d'étapes : on demande une réponse finale sans outils
    messages.append({"role": "user", "content": "Donne maintenant ta réponse finale sans appeler d'outil."})
    msg = llm.chat(messages)
    return (msg.content or "").strip(), trace
