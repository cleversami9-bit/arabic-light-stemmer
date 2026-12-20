"""CLI: python -m arabic_light_stemmer كلمة أخرى | --text '...' | --file -"""
from __future__ import annotations

import argparse
import json
import sys

from .stemmer import stem, stem_text


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Light Arabic stemmer.")
    p.add_argument("words", nargs="*", help="words to stem")
    p.add_argument("--text", help="stem a whole text")
    p.add_argument("--file", help="read a UTF-8 file ('-' for stdin)")
    p.add_argument("--drop-stopwords", action="store_true")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    if args.words:
        pairs = [(w, stem(w)) for w in args.words]
        if args.json:
            print(json.dumps({"stems": [{"word": w, "stem": s} for w, s in pairs]}, ensure_ascii=False))
        else:
            for w, s in pairs:
                print(f"{w}\t{s}")
        return 0

    text = args.text
    if text is None and args.file:
        text = sys.stdin.read() if args.file == "-" else open(args.file, encoding="utf-8").read()
    if text is None:
        text = sys.stdin.read()
    stems = stem_text(text, drop_stopwords=args.drop_stopwords)
    print(json.dumps(stems, ensure_ascii=False) if args.json else " ".join(stems))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
