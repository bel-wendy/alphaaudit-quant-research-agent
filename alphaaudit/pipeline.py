"""Les quatre niveaux d'AlphaAudit, derrière une seule fonction `ask(question, level)`.

Niveau 0 : LLM seul.
Niveau 1 : RAG (passages numérotés + citations).
Niveau 2 : agent outillé. Il part des passages du niveau 1, puis peut relancer une recherche, calculer
           et écrire dans le registre (avec confirmation).
           Variante « controle » : quand l'agent demande une précision, un appel séparé vérifie
           qu'elle est utile ; sinon l'agent recommence une seule fois.
Niveau 3 : niveau 2 + relecteur sceptique (multi-agents), une seule révision au plus.
"""
from .agent import deny, run_agent
from .grading import first_marker
from .prompts import (AGENT_HINT, LEVEL1_TEMPLATE, REVIEW_TEMPLATE, REVIEWER_PROMPT,
                      REVISION_TEMPLATE, SORT_HINTS, SORT_PROMPT, SYSTEM_PROMPT)


def format_passages(passages):
    return "\n".join(f"[{i}] {p['text']}" for i, p in enumerate(passages, start=1))


class AlphaAudit:
    def __init__(self, llm, retriever=None, toolbox=None, check_clarification=False):
        self.llm = llm
        self.retriever = retriever
        self.toolbox = toolbox
        self.check_clarification = check_clarification  # variante « controle » du niveau 2

    def ask(self, question, level, confirm=deny):
        self.llm.reset_counters()
        out = {"passages": [], "retrieved_docs": [], "tool_calls": [], "tool_outputs": [],
               "confirmation_requested": False, "review": None}
        system = {"role": "system", "content": SYSTEM_PROMPT}

        if level == 0:
            msg = self.llm.chat([system, {"role": "user", "content": question}])
            out["answer"] = (msg.content or "").strip()

        elif level == 1:
            passages = self.retriever.search(question)
            user = LEVEL1_TEMPLATE.format(passages=format_passages(passages), question=question)
            msg = self.llm.chat([system, {"role": "user", "content": user}])
            out["answer"] = (msg.content or "").strip()
            out["passages"] = passages
            out["retrieved_docs"] = [p["doc"] for p in passages]

        elif level in (2, 3):
            self.toolbox.reset()
            # L'agent part des mêmes passages que le niveau 1 : la seule différence, ce sont les outils.
            passages = self.toolbox.execute("rechercher_documents", {"requete": question})
            user = LEVEL1_TEMPLATE.format(passages=passages, question=question)
            messages = [system, {"role": "user", "content": f"{user}\n\n{AGENT_HINT}"}]
            answer, trace = run_agent(self.llm, self.toolbox, messages, confirm)
            trace.insert(0, {"outil": "rechercher_documents", "arguments": {"requete": question},
                             "resultat": passages})

            if self.check_clarification and first_marker(answer) == "clarify":
                answer, more = self._check(question, answer, messages, confirm)
                trace += more

            if level == 3:
                answer, more = self._review(question, answer, messages, confirm)
                trace += more

            out["answer"] = answer
            out["passages"] = list(self.toolbox.passages)
            out["retrieved_docs"] = list(self.toolbox.retrieved_docs)
            out["tool_outputs"] = list(self.toolbox.outputs)
            out["tool_calls"] = [t["outil"] for t in trace]
            out["confirmation_requested"] = "CONFIRMATION_DEMANDEE" in out["tool_calls"]
        else:
            raise ValueError("level doit valoir 0, 1, 2 ou 3")

        out["evidence"] = format_passages(out["passages"]) + "\n" + "\n".join(out["tool_outputs"])
        out.update(tokens_in=self.llm.tokens_in, tokens_out=self.llm.tokens_out,
                   latency_s=round(self.llm.latency, 3), llm_calls=self.llm.calls, cost=self.llm.cost())
        return out

    def _check(self, question, answer, messages, confirm):
        """L'agent demande une précision : un appel séparé, qui ne voit pas sa réponse, trie la question.
        A (claire) ou B (sans réponse possible) : l'agent recommence une fois avec cette décision.
        C (vague) : sa demande de précision est gardée."""
        sort = self.llm.chat([{"role": "system", "content": SORT_PROMPT},
                              {"role": "user", "content": question}]).content or ""
        letter = sort.strip(" *\n").upper()[:1]
        step = {"outil": f"CONTROLE_{letter}", "arguments": {}, "resultat": answer}
        if letter not in SORT_HINTS:
            return answer, [step]
        # On repart des deux premiers messages : en relisant sa réponse, le modèle a tendance à la répéter.
        retry = [messages[0], {"role": "user", "content": messages[1]["content"] + SORT_HINTS[letter]}]
        new_answer, trace = run_agent(self.llm, self.toolbox, retry, confirm)
        return new_answer, [step] + trace

    def _review(self, question, answer, messages, confirm):
        """Le relecteur lit la réponse et les preuves ; si besoin, l'agent révise une fois."""
        # Les calculs d'abord : si les preuves sont trop longues, on coupe les passages, pas les chiffres.
        evidence = "\n".join(self.toolbox.outputs) + "\n" + format_passages(self.toolbox.passages)
        review = self.llm.chat([
            {"role": "system", "content": REVIEWER_PROMPT},
            {"role": "user", "content": REVIEW_TEMPLATE.format(
                question=question, answer=answer, evidence=evidence[:12000] or "(aucune)")},
        ]).content or ""
        self.last_review = review.strip()
        if review.strip(" *#\n").upper().startswith("VALIDE"):
            return answer, [{"outil": "RELECTURE_VALIDE", "arguments": {}, "resultat": review}]
        messages.append({"role": "assistant", "content": answer})
        messages.append({"role": "user", "content": REVISION_TEMPLATE.format(feedback=review.strip())})
        new_answer, trace = run_agent(self.llm, self.toolbox, messages, confirm, max_steps=4)
        return new_answer, [{"outil": "RELECTURE_A_CORRIGER", "arguments": {}, "resultat": review}] + trace
