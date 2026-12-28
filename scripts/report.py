"""Render docs/index.html from results/*.json.

Every number comes from a benchmark run that is committed next to it, including the
smaller sample, so the stability claim on the page is checkable rather than asserted.
"""
from __future__ import annotations

import json
from pathlib import Path

RESULTS = Path("results")
DOCS = Path("docs")
NAMES = {"raw": "raw tokens", "folded": "folded only", "stemmed": "folded + light stemmer",
         "stemmed+": "folded + stemmer + stopwords"}

STYLE = """
:root { --ink:#14161b; --soft:#5b6270; --line:#e3e6eb; --accent:#0f766e; --bg:#fcfdfd; }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
  font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif; }
main { max-width:900px; margin:0 auto; padding:54px 24px 92px; }
h1 { font-size:34px; line-height:1.2; margin:0 0 10px; letter-spacing:-.02em; }
h2 { font-size:20px; margin:44px 0 12px; }
p { margin:0 0 14px; }
.lede { font-size:19px; color:var(--soft); margin-bottom:24px; }
code { background:#eaf5f3; padding:1px 5px; border-radius:4px; font-size:14px; }
table { width:100%; border-collapse:collapse; margin:12px 0 8px; font-size:15px; }
th, td { text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); }
th { font-weight:600; color:var(--soft); font-size:13px; text-transform:uppercase; letter-spacing:.04em; }
td.num, th.num { text-align:right; font-variant-numeric:tabular-nums;
  font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }
tr.best td { background:#f0fdfa; }
.cards { display:grid; grid-template-columns:repeat(auto-fit,minmax(180px,1fr)); gap:14px; margin:18px 0 6px; }
.card { border:1px solid var(--line); border-radius:10px; padding:14px 16px; background:#fff; }
.card .k { font-size:12px; text-transform:uppercase; letter-spacing:.05em; color:var(--soft); }
.card .v { font-size:26px; font-weight:600; letter-spacing:-.02em; }
.card .s { font-size:13px; color:var(--soft); }
.note { border-left:3px solid var(--accent); padding:10px 0 10px 16px; color:var(--soft); margin:18px 0; }
.demo { border:1px solid var(--line); border-radius:12px; padding:18px; background:#fff; margin:16px 0; }
input { width:100%; font:inherit; padding:12px; border:1px solid var(--line); border-radius:8px; direction:rtl; }
#out { margin-top:12px; font-family:ui-monospace,Menlo,monospace; font-size:14px; line-height:1.9; }
.chip { background:#eaf5f3; border-radius:6px; padding:2px 8px; margin-right:6px; display:inline-block; }
footer { margin-top:52px; padding-top:18px; border-top:1px solid var(--line); color:var(--soft); font-size:14px; }
"""


def load(name: str) -> dict:
    return json.loads((RESULTS / name).read_text(encoding="utf-8"))


def table(payload: dict) -> str:
    rows = []
    best = max(payload["policies"].items(), key=lambda item: item[1]["ndcg@10"])[0]
    for policy, values in payload["policies"].items():
        rows.append(
            f"<tr{' class=best' if policy == best else ''}><td>{NAMES[policy]}</td>"
            f"<td class='num'>{values['ndcg@10']:.4f}</td>"
            f"<td class='num'>{values['map@100']:.4f}</td>"
            f"<td class='num'>{values['recall@100']:.4f}</td>"
            f"<td class='num'>{values['vocabulary']:,}</td>"
            f"<td class='num'>{values['tokens_per_passage']:.2f}</td></tr>")
    return "".join(rows)


def write() -> Path:
    main_run = load("benchmark.json")
    small = load("benchmark_60k.json")
    policies = main_run["policies"]
    raw = policies["raw"]
    stemmed = policies["stemmed"]
    folded = policies["folded"]
    stop = policies["stemmed+"]
    gain = stemmed["ndcg@10"] - raw["ndcg@10"]
    fold_gain = folded["ndcg@10"] - raw["ndcg@10"]
    stem_gain = stemmed["ndcg@10"] - folded["ndcg@10"]
    stop_delta = stop["ndcg@10"] - stemmed["ndcg@10"]
    vocab_ratio = 1 - stemmed["vocabulary"] / raw["vocabulary"]

    page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>A light Arabic stemmer, measured on retrieval</title>
<style>{STYLE}</style></head>
<body><main>
<h1>A light Arabic stemmer, measured on retrieval</h1>
<p class="lede">Stripping the article and one suffix is the cheap way to make Arabic search work.
This is what it actually buys: {main_run['queries_scored']:,} judged queries over
{main_run['sample_passages']:,} real passages, four tokenisation policies, one BM25 scorer.</p>

<div class="cards">
  <div class="card"><div class="k">nDCG@10, stemmed</div><div class="v">{stemmed['ndcg@10']:.3f}</div>
    <div class="s">raw tokens: {raw['ndcg@10']:.3f}</div></div>
  <div class="card"><div class="k">gain from stemming</div><div class="v">+{gain:.3f}</div>
    <div class="s">{gain / raw['ndcg@10'] * 100:.0f}% over raw tokens</div></div>
  <div class="card"><div class="k">vocabulary removed</div><div class="v">{vocab_ratio * 100:.0f}%</div>
    <div class="s">{raw['vocabulary']:,} terms become {stemmed['vocabulary']:,}</div></div>
  <div class="card"><div class="k">stopword removal</div><div class="v">{stop_delta:+.3f}</div>
    <div class="s">nDCG@10, after stemming</div></div>
</div>

<h2>What was measured</h2>
<p>A deterministic sample of {main_run['sample_passages']:,} passages from the MIRACL Arabic corpus
(every third passage of the first shard), the MIRACL dev judgments restricted to the passages that
made it into the sample, and the {main_run['queries_scored']:,} queries that still had at least one
relevant passage left. Queries with nothing relevant in the sample are dropped rather than scored as
zero, which would have dragged every policy down by the same amount and made the comparison look
tighter than it is. Scoring is BM25 with k1=1.2, b=0.75, ranked to depth 100.</p>

<table>
<thead><tr><th>policy</th><th class="num">nDCG@10</th><th class="num">MAP@100</th>
<th class="num">R@100</th><th class="num">vocabulary</th><th class="num">tokens/passage</th></tr></thead>
<tbody>{table(main_run)}</tbody></table>

<h2>What each step is worth</h2>
<table>
<thead><tr><th>change</th><th class="num">nDCG@10</th><th>reading</th></tr></thead>
<tbody>
<tr><td>raw to folded</td><td class="num">{fold_gain:+.4f}</td>
<td>folding alef and ya forms alone is worth {fold_gain / raw['ndcg@10'] * 100:.0f}%: the same word
written with a different hamza stops being a different word.</td></tr>
<tr><td>folded to stemmed</td><td class="num">{stem_gain:+.4f}</td>
<td>the affix stripping the library exists for. It is the larger of the two steps.</td></tr>
<tr><td>stemmed to stemmed + stopwords</td><td class="num">{stop_delta:+.4f}</td>
<td>slightly negative. Dropping stopwords shortens the query and costs a little recall; BM25's
idf already discounts those terms, so the removal buys nothing here.</td></tr>
</tbody></table>

<div class="note">The stopword result is the one that surprised me. The library ships the list
because most pipelines want it, and this measurement says it is not free: at this sample it costs
{abs(stop_delta):.4f} nDCG@10 after stemming. It is reported rather than removed from the page,
because a number that only ever flatters the library is not a measurement.</div>

<h2>Does the sample change the answer?</h2>
<p>The same experiment on a smaller sample, kept in the repository so the claim is checkable:</p>
<table>
<thead><tr><th>policy</th><th class="num">{small['sample_passages']:,} passages</th>
<th class="num">{main_run['sample_passages']:,} passages</th>
<th class="num">change</th></tr></thead>
<tbody>
{"".join(f"<tr><td>{NAMES[policy]}</td>"
         f"<td class='num'>{small['policies'][policy]['ndcg@10']:.4f}</td>"
         f"<td class='num'>{policies[policy]['ndcg@10']:.4f}</td>"
         f"<td class='num'>{policies[policy]['ndcg@10'] - small['policies'][policy]['ndcg@10']:+.4f}</td></tr>"
         for policy in NAMES)}
</tbody></table>
<p>The ordering is identical at both sizes and the gaps keep their shape, which is the point: a
difference that flips when the sample doubles is noise, and this one does not. The absolute values
differ because a bigger sample contains more of each query's relevant passages, which makes every
policy look different in absolute terms.</p>

<h2>Try it</h2>
<div class="demo">
<p style="color:var(--soft);font-size:14px;margin-top:0">The stemmer is a handful of rules, so it
runs here in the browser with the same prefix and suffix tables as the Python package. Type an
Arabic word or sentence.</p>
<input id="text" value="المدارس والطلاب مهندسين" dir="rtl">
<div id="out"></div>
</div>

<h2>What this does not do</h2>
<ul>
<li>No root extraction. "مدرسة" and "دراسة" share a root and stay different stems here, which is why
this is called light stemming: it is safe, not thorough.</li>
<li>The rules are Egyptian/Modern Standard Arabic oriented. Gulf and Maghrebi orthography is only
partly covered by the alef and ya folding.</li>
<li>One scorer (BM25), one collection. A neural retriever would change the absolute numbers and might
change the ordering of the two smaller steps.</li>
<li>The sample is one shard of one corpus, not the whole collection; the page says so above every
number it reports.</li>
</ul>

<h2>Run it</h2>
<pre style="background:#fff;border:1px solid var(--line);border-radius:8px;padding:14px;overflow-x:auto;font-size:13px;font-family:ui-monospace,Menlo,monospace">pip install -r requirements.txt
python -m arabic_light_stemmer المدارس المهندسين
python -m pytest -q
python scripts/benchmark.py --sample 120000 --out results/benchmark.json
python scripts/report.py</pre>

<footer>Numbers read from <code>results/benchmark.json</code> and
<code>results/benchmark_60k.json</code>. Corpus: MIRACL Arabic (miracl/miracl-corpus).</footer>
</main>
<script>
const ARTICLES = ["وال", "بال", "كال", "فال", "لل", "ال"];
const PREFIXES = ["و", "ف", "ب", "ك", "ل"];
const SUFFIXES = ["كما", "هما", "يات", "ات", "ون", "ين", "ان", "ها", "هم", "هن", "كم", "نا", "ه", "ة", "ي", "ك"];
const DIACRITICS = /[\\u064b-\\u0652\\u0670\\u06d6-\\u06ed]/g;
function fold(text) {{
  let t = text.replace(DIACRITICS, "").replace(/\\u0640/g, "");
  for (const form of ["\\u0622", "\\u0623", "\\u0625", "\\u0671"]) t = t.split(form).join("\\u0627");
  for (const form of ["\\u0649", "\\u0626"]) t = t.split(form).join("\\u064a");
  return t;
}}
function stem(word) {{
  let w = fold(word).trim();
  if (w.length <= 3) return w;
  for (const art of ARTICLES) {{
    if (w.startsWith(art) && w.length - art.length >= 3) {{ w = w.slice(art.length); break; }}
  }}
  for (const suf of SUFFIXES) {{
    if (w.endsWith(suf) && w.length - suf.length >= 3) {{ w = w.slice(0, w.length - suf.length); break; }}
  }}
  if (w.length >= 5) {{
    for (const pre of PREFIXES) {{
      if (w.startsWith(pre) && w.length - 1 >= 3) {{ w = w.slice(1); break; }}
    }}
  }}
  return w;
}}
const input = document.getElementById("text");
const out = document.getElementById("out");
function render() {{
  const words = input.value.split(/[\\s\\u060c\\u061b\\u061f.,!?؛،]+/).filter(Boolean);
  out.innerHTML = words.map((w) => `<span class="chip">${{w}} &rarr; ${{stem(w)}}</span>`).join("");
}}
input.addEventListener("input", render);
render();
window.stemInPage = stem;
</script>
</body></html>
"""
    DOCS.mkdir(exist_ok=True)
    (DOCS / "index.html").write_text(page, encoding="utf-8")
    return DOCS / "index.html"


if __name__ == "__main__":
    print(f"wrote {write()}")
