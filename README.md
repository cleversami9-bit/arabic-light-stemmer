# arabic-light-stemmer

A light Arabic stemmer in plain Python: strips the definite article and common proclitics, then one
suffix, with length guards so short words survive. No root extraction, no dictionaries, no
dependencies. Light stemming is the cheap, safe option when you need Arabic search or keyword
matching and full morphological analysis is overkill: "المدارس" and "مدارس" collapse to the same
term, but the stem stays readable.

Live page with the measurement and a demo that stems in your browser:
**https://cleversami9-bit.github.io/arabic-light-stemmer/**

## What stemming is worth, measured

The library used to be a set of rules with a table of examples. It is now measured on retrieval:
810 judged queries over 120,000 passages from the MIRACL Arabic
corpus, four tokenisation policies, one BM25 scorer.

| policy | nDCG@10 | MAP@100 | R@100 | vocabulary | tokens/passage |
| --- | --- | --- | --- | --- | --- |
| raw tokens | 0.4811 | 0.4292 | 0.8587 | 492,970 | 61.91 |
| folded only | 0.5142 | 0.4605 | 0.8891 | 407,264 | 61.91 |
| folded + light stemmer | **0.5596** | **0.4976** | **0.9328** | 205,818 | 61.91 |
| folded + stemmer + stopwords | 0.5525 | 0.4935 | 0.9312 | 205,771 | 53.41 |

Three things that are worth knowing before using it:

- **Stemming is worth +0.0785 nDCG@10 over raw tokens**, and it halves the
  vocabulary (492,970 terms become 205,818).
- **Folding alone gets +0.0331 of that**, so a project that can only afford one
  step should fold, not stem.
- **Dropping stopwords costs -0.0071 nDCG@10** after stemming. BM25's idf
  already discounts those terms, so the removal shortens the query without buying anything. The
  stopword list is still shipped, because most pipelines want it, but the number is on the page.

The same experiment at 60,000 passages gives the same ordering with the same shape
of gaps (0.6016 for the stemmed policy against 0.5231 raw),
which is the check that the differences are not sample noise. Both runs are committed in `results/`.

## Install and use

```bash
git clone https://github.com/cleversami9-bit/arabic-light-stemmer
cd arabic-light-stemmer
pip install -r requirements.txt   # pytest only; there are no runtime deps
```

```python
from arabic_light_stemmer import stem, stem_text

stem("المدرسة")          # 'مدرس'
stem("مهندسين")          # 'مهندس'
stem_text("الطلاب في المدارس")              # ['طالب', 'في', 'مدرس']
stem_text("الطلاب في المدارس", drop_stopwords=True)   # ['طالب', 'مدرس']
```

CLI:

```bash
python -m arabic_light_stemmer المدارس كتابها
python -m arabic_light_stemmer --text "الطلاب في المدارس" --drop-stopwords --json
```

## What it does

1. Normalise: remove tashkeel and tatweel, fold آ أ إ ٱ → ا and ى ئ → ي.
2. Strip one definite article / proclitic: وال بال كال فال لل ال.
3. Strip one one-letter prefix (و ف ب ك ل) — only from words of 5+ letters.
4. Strip one suffix, longest match first: كما هما تها يات ات ون ين ان ها هم هن كم نا ه ة ي ك.
5. Never stem below three letters.

## What is real, what is not

- The affix tables, the length guards and the stopword list are all in this
  repo and covered by tests. Nothing is mocked and there is no trained model.
- It is **not** the full ISRI stemmer and it does **not** find roots: "كتاب"
  stems to "كتاب", not to "كتب".
- Known limitation, tested and documented: a one-letter prefix is only stripped
  from words of five letters or more, so "وبيت" stays "وبيت". That trade keeps
  real words like "كتاب" from losing their first letter.

## Tests

```bash
python -m pytest -q     # 23 tests (14 parametrised stems + 9 tests)
```

CI runs the same command on Python 3.10 and 3.12.

## License

MIT.
