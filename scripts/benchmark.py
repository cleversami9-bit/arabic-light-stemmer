"""Does light stemming help Arabic retrieval? Measured, not assumed.

The library ships four policies, and this compares them on the same corpus and the
same judgments:

    raw        tokens as written, no folding, no stemming
    folded     diacritics and tatweel stripped, alef/ya forms folded
    stemmed    folded, then the light stemmer
    stemmed+   stemmed, then stopwords dropped

The corpus is a deterministic sample of MIRACL Arabic passages; the judgments are
MIRACL's dev qrels restricted to the passages that made it into the sample, and the
queries with no relevant passage left are dropped rather than scored as zero. The
sample size and the surviving query count are on the page, because a retrieval number
without them is not a measurement.

    python scripts/benchmark.py --sample 150000
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
import sys
import time
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from arabic_light_stemmer import stem  # noqa: E402
from arabic_light_stemmer.stemmer import STOPWORDS, light_normalize  # noqa: E402

MIRACL = Path("/tmp/scratch/miracl/ar")
RESULTS = Path("results")
SPLIT = re.compile(r"[\s\u060c\u061b\u061f.,!?؛،\"'()\-]+")
K1, B = 1.2, 0.75
POLICIES = ("raw", "folded", "stemmed", "stemmed+")


def tokenize(text: str, policy: str) -> list[str]:
    tokens = [token for token in SPLIT.split(text) if len(token) > 1]
    if policy == "raw":
        return tokens
    folded = [light_normalize(token) for token in tokens]
    if policy == "folded":
        return [token for token in folded if token]
    stems = [stem(token) for token in folded]
    if policy == "stemmed":
        return stems
    return [token for token in stems if token not in STOPWORDS]


def load_sample(limit: int) -> tuple[list[str], list[str]]:
    """Every k-th passage of the first shard, so the sample is deterministic and
    spread through the shard rather than the first N documents."""
    shard = sorted(MIRACL.glob("docs-*.jsonl.gz"))[0]
    docnos: list[str] = []
    texts: list[str] = []
    with gzip.open(shard, "rt", encoding="utf-8") as handle:
        for index, line in enumerate(handle):
            if index % 3:            # one passage in three
                continue
            record = json.loads(line)
            docnos.append(record["docid"])
            texts.append(record["text"])
            if len(docnos) >= limit:
                break
    return docnos, texts


def build(texts: list[str], policy: str) -> dict:
    postings: dict[str, dict[int, int]] = defaultdict(dict)
    lengths = []
    for index, text in enumerate(texts):
        tokens = tokenize(text, policy)
        lengths.append(len(tokens))
        for token in tokens:
            postings[token][index] = postings[token].get(index, 0) + 1
    return {"postings": postings, "lengths": lengths,
            "average": sum(lengths) / max(1, len(lengths)), "documents": len(texts)}


def search(index: dict, query: str, policy: str, limit: int = 100) -> list[str]:
    tokens = tokenize(query, policy)
    scores: dict[int, float] = defaultdict(float)
    for token in dict.fromkeys(tokens):
        posting = index["postings"].get(token)
        if not posting:
            continue
        df = len(posting)
        weight = math.log(1.0 + (index["documents"] - df + 0.5) / (df + 0.5))
        for doc, tf in posting.items():
            length = index["lengths"][doc]
            scores[doc] += weight * (tf * (K1 + 1)) / (
                tf + K1 * (1 - B + B * length / index["average"]))
    best = sorted(scores.items(), key=lambda item: -item[1])[:limit]
    return [str(doc) for doc, _ in best]


def ndcg_at(ranked: list[str], relevant: set[str], k: int = 10) -> float:
    gains = [1.0 if doc in relevant else 0.0 for doc in ranked[:k]]
    dcg = sum(gain / math.log2(rank + 2) for rank, gain in enumerate(gains))
    ideal = sum(1 / math.log2(rank + 2) for rank in range(min(len(relevant), k)))
    return dcg / ideal if ideal else 0.0


def average_precision(ranked: list[str], relevant: set[str], k: int = 100) -> float:
    if not relevant:
        return 0.0
    hits = 0
    total = 0.0
    for rank, doc in enumerate(ranked[:k], start=1):
        if doc in relevant:
            hits += 1
            total += hits / rank
    return total / len(relevant)


def recall_at(ranked: list[str], relevant: set[str], k: int = 100) -> float:
    return len(relevant & set(ranked[:k])) / len(relevant) if relevant else 0.0


def evaluate(index: dict, policy: str, queries: list[tuple[str, str]], qrels: dict[str, set[str]],
             docnos: list[str]) -> dict:
    ndcg, ap, recall = [], [], []
    for qid, text in queries:
        relevant = qrels.get(qid)
        if not relevant:
            continue
        # search ranks document positions; the judgments use MIRACL's docnos, and
        # comparing the two directly scored every query zero, which is what the first
        # run of this script reported
        ranked = [docnos[int(position)] for position in search(index, text, policy)]
        ndcg.append(ndcg_at(ranked, relevant))
        ap.append(average_precision(ranked, relevant))
        recall.append(recall_at(ranked, relevant))
    count = len(ndcg)
    return {"queries": count,
            "ndcg@10": round(sum(ndcg) / count, 4) if count else 0.0,
            "map@100": round(sum(ap) / count, 4) if count else 0.0,
            "recall@100": round(sum(recall) / count, 4) if count else 0.0}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sample", type=int, default=150_000)
    parser.add_argument("--out", default="results/benchmark.json")
    args = parser.parse_args(argv)
    started = time.time()

    docnos, texts = load_sample(args.sample)
    print(f"sample: {len(texts):,} passages", flush=True)
    in_sample = set(docnos)

    qrels: dict[str, set[str]] = defaultdict(set)
    with open(MIRACL / "qrels-dev.tsv", encoding="utf-8") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 4 and int(parts[3]) > 0 and parts[2] in in_sample:
                qrels[parts[0]].add(parts[2])
    queries = []
    with open(MIRACL / "topics-dev.tsv", encoding="utf-8") as handle:
        for line in handle:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2:
                queries.append((parts[0], parts[1]))
    kept = [(qid, text) for qid, text in queries if qid in qrels]
    print(f"queries with at least one relevant passage in the sample: {len(kept):,} of {len(queries):,}", flush=True)

    payload = {"sample_passages": len(texts), "queries_total": len(queries),
               "queries_scored": len(kept), "policies": {}}
    for policy in POLICIES:
        index_started = time.time()
        index = build(texts, policy)
        index_seconds = time.time() - index_started
        result = evaluate(index, policy, kept, qrels, docnos)
        tokens = sum(index["lengths"])
        payload["policies"][policy] = {
            **result,
            "vocabulary": len(index["postings"]),
            "tokens": tokens,
            "tokens_per_passage": round(tokens / len(texts), 2),
            "index_seconds": round(index_seconds, 1),
        }
        print(f"{policy:9} nDCG@10 {result['ndcg@10']:.4f}  MAP@100 {result['map@100']:.4f}  "
              f"R@100 {result['recall@100']:.4f}  vocab {len(index['postings']):,}  ({index_seconds:.0f}s)",
              flush=True)

    payload["seconds"] = round(time.time() - started, 1)
    RESULTS.mkdir(exist_ok=True)
    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {destination} in {payload['seconds']}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
