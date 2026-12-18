"""BM25 écrit à la main (composant sans framework)."""
import math
import re
import unicodedata
from collections import Counter

STOPWORDS = set("""
le la les un une des de du d l et ou en au aux a à est sont ce cet cette ces que qui quoi
dans par pour sur avec sans plus moins se sa son ses leur leurs il elle ils elles on nous vous
quel quelle quels quelles comment combien pourquoi y t ne pas
the of and or in on for to a an is are by with from as at this that be
""".split())


def tokenize(text):
    """Minuscules, sans accents, découpage sur tout ce qui n'est pas lettre ou chiffre."""
    text = unicodedata.normalize("NFKD", text.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    tokens = re.findall(r"[a-z0-9]+", text)
    return [t for t in tokens if t not in STOPWORDS]


class BM25:
    def __init__(self, documents, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.docs = [tokenize(d) for d in documents]
        self.doc_len = [len(d) for d in self.docs]
        self.avgdl = sum(self.doc_len) / len(self.docs)
        self.tf = [Counter(d) for d in self.docs]
        df = Counter()
        for d in self.docs:
            df.update(set(d))
        n = len(self.docs)
        # idf lissé (toujours positif)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query):
        q = tokenize(query)
        result = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            norm = self.k1 * (1 - self.b + self.b * self.doc_len[i] / self.avgdl)
            for t in q:
                if t in tf:
                    f = tf[t]
                    s += self.idf[t] * f * (self.k1 + 1) / (f + norm)
            result.append(s)
        return result

    def search(self, query, k=5):
        s = self.scores(query)
        order = sorted(range(len(s)), key=lambda i: s[i], reverse=True)
        return [i for i in order[:k] if s[i] > 0]
