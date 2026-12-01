"""BM25 over policy chunks. Lexical on purpose: retrieval isn't what this workshop is about,
and it keeps the image small and the labs free of embedding-model downloads.
Arabic is normalised (diacritics, alef/ya/ta-marbuta variants, common prefixes)."""
import math
import os
import re
from collections import Counter
from typing import Dict, List

_DIAC = re.compile(r"[ً-ْـ]")
_TOKEN = re.compile(r"[\w]+", re.UNICODE)
_AR_PREFIXES = ("وال", "بال", "لل", "ال", "و", "ب", "ل")


def _norm_ar(tok: str) -> str:
    tok = _DIAC.sub("", tok)
    tok = re.sub("[إأآ]", "ا", tok).replace("ى", "ي").replace("ة", "ه")
    for p in _AR_PREFIXES:
        if tok.startswith(p) and len(tok) - len(p) >= 3:
            return tok[len(p):]
    return tok


def tokenize(text: str) -> List[str]:
    return [_norm_ar(t.lower()) for t in _TOKEN.findall(text)]


def _chunks(doc_id: str, text: str) -> List[Dict]:
    out = []
    for i, para in enumerate(p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()):
        out.append({"id": f"{doc_id}#{i}", "doc": doc_id, "text": para})
    return out


class BM25:
    def __init__(self, data_dir: str, k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.chunks: List[Dict] = []
        for fn in sorted(os.listdir(data_dir)):
            if fn.endswith(".md"):
                with open(os.path.join(data_dir, fn), encoding="utf-8") as f:
                    self.chunks += _chunks(fn[:-3], f.read())
        self.tf = [Counter(tokenize(c["text"])) for c in self.chunks]
        self.dl = [sum(t.values()) for t in self.tf]
        self.avgdl = sum(self.dl) / max(len(self.dl), 1)
        df = Counter(w for t in self.tf for w in t)
        n = len(self.chunks)
        self.idf = {w: math.log(1 + (n - d + 0.5) / (d + 0.5)) for w, d in df.items()}

    def search(self, query: str, k: int = 3) -> List[Dict]:
        q = tokenize(query)
        scored = []
        for i, tf in enumerate(self.tf):
            s = 0.0
            for w in q:
                if w in tf:
                    f = tf[w]
                    s += self.idf[w] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.dl[i] / self.avgdl))
            if s > 0:
                scored.append((s, i))
        scored.sort(reverse=True)
        return [{**self.chunks[i], "score": round(s, 3)} for s, i in scored[:k]]
