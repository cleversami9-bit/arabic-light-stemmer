"""A light Arabic stemmer: strip a small set of prefixes and suffixes.

This is the "light stemming" family (as in Light10): no root extraction, no
morphological analysis, just conservative affix stripping with length guards
so short words are left alone.
"""
from __future__ import annotations

import re

DIACRITICS = re.compile("[\u064b-\u0652\u0670\u06d6-\u06ed]")
TATWEEL = "\u0640"
MIN_STEM = 3          # never strip down below three letters
MIN_PREFIXED = 5      # only strip a one-letter prefix from 5+ letter words

# Longest first: the article with its proclitic (وال، بال، كال، فال، لل) then ال.
ARTICLES = ("وال", "بال", "كال", "فال", "لل", "ال")
ONE_LETTER_PREFIXES = ("و", "ف", "ب", "ك", "ل")

# Longest first so "معلمات" loses "ات" not "ت", and "كتابها" loses "ها".
SUFFIXES = (
    "كما", "هما", "يات", "ات", "ون", "ين", "ان",
    "ها", "هم", "هن", "كم", "نا", "ه", "ة", "ي", "ك",
)

STOPWORDS = frozenset(
    """في من على إلى الى عن مع هذا هذه ذلك تلك التي الذي الذين ان أن إن
    كان كانت يكون تكون ما لا لم لن قد كل بعض غير بين عند منذ حتى إذا اذا
    ثم أو او و ثم هو هي هم هن أنا انا نحن انت أنت كنت ليس لي له لها به بها
    كما لكن بل أي اي نعم""".split()
)


def light_normalize(text: str) -> str:
    """Strip diacritics and tatweel, fold alef and ya forms."""
    text = DIACRITICS.sub("", text).replace(TATWEEL, "")
    for form in "\u0622\u0623\u0625\u0671":
        text = text.replace(form, "\u0627")
    for form in "\u0649\u0626":
        text = text.replace(form, "\u064a")
    return text


def _strip_suffix(word: str) -> str:
    for suf in SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= MIN_STEM:
            return word[: -len(suf)]
    return word


def stem(word: str) -> str:
    """Stem one word."""
    w = light_normalize(word).strip()
    if len(w) <= MIN_STEM:
        return w
    # Article first, then one suffix, then (only if the word is still long) a
    # one-letter proclitic: "كتابها" must not lose its "ك".
    for art in ARTICLES:
        if w.startswith(art) and len(w) - len(art) >= MIN_STEM:
            w = w[len(art):]
            break
    w = _strip_suffix(w)
    if len(w) >= MIN_PREFIXED:
        for pre in ONE_LETTER_PREFIXES:
            if w.startswith(pre) and len(w) - 1 >= MIN_STEM:
                w = w[1:]
                break
    return w


def stem_text(text: str, drop_stopwords: bool = False) -> list[str]:
    """Stem every whitespace-separated token in a text."""
    tokens = [t for t in re.split(r"[\s\u060c\u061b\u061f.,!?؛،]+", light_normalize(text)) if t]
    if drop_stopwords:
        tokens = [t for t in tokens if t not in STOPWORDS]
    return [stem(t) for t in tokens]


def is_stopword(word: str) -> bool:
    return light_normalize(word).strip() in STOPWORDS
