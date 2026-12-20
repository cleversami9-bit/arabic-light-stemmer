# arabic-light-stemmer

A light Arabic stemmer in plain Python: strips the definite article and common
proclitics, then one suffix, with length guards so short words survive.
No root extraction, no dictionaries, no dependencies.

Light stemming is the cheap, safe option when you need Arabic text search or
keyword matching and full morphological analysis is overkill: "المدارس" and
"مدارس" collapse to the same term, but the stem stays readable.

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
