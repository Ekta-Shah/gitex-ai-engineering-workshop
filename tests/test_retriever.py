import json, os
from app.retriever import BM25

D = os.path.join(os.path.dirname(__file__), "..", "data")
ix = BM25(os.path.join(D, "policies"))
QS = [json.loads(l) for l in open(os.path.join(D, "eval_questions.jsonl"), encoding="utf-8")]


def test_retrieval_hits_expected_doc_in_top3():
    miss = [q["q"] for q in QS if not any(h["doc"] == q["doc"] for h in ix.search(q["q"], 3))]
    assert not miss, miss
