"""shamy-arabic-nlp's tokenizer against pyarabic's on real Arabic text.

    python -m pip install pyarabic
    python benchmarks/tokenize_compare.py            # the bundled corpus
    python benchmarks/tokenize_compare.py --file my.txt

The corpus is every sentence in the library's own seed corpus, a chat-style paragraph set, and
20,000 characters of the Arabic Wikipedia article "القاهرة" (retrieved 2026-12-10, CC BY-SA
4.0) in ``benchmarks/data/cairo-wikipedia.txt``. Pass ``--file`` to run it on your own text.

Two counts matter more than the speed. ``glued`` counts punctuation characters that come back
attached to a word, which is what makes a token stream unusable for matching. ``number runs
broken apart`` counts numbers such as ``1,250`` that did not survive as one token. Both are
counted the same way for both libraries, from the text itself.
"""

import argparse
import pathlib
import re
import sys
import time
from importlib.metadata import version

import pyarabic.araby as araby

from shamy_arabic._corpus import TEST, TRAIN
from shamy_arabic.tokenize import tokenize

HERE = pathlib.Path(__file__).resolve().parent
CHAT = """وبعدين قالّي: «الكتاب ده مش بتاعي»، والساعة 3:30 م دفع 1,250 جنيه في 2024!
شوف https://example.com/a?b=1 و #عربي_جديد و @user_1، ولا تنسى 50% من الحساب.
مُحَمَّد محـــمد don't e-mail بالتوفيق inshallah 😀 ١٢٣ ۱۲۳ 3.14"""

PUNCT = set("\u060c\u061b\u061f\u066a\u066b\u066c\u066d\u06d4.,:;!?()[]{}\u00ab\u00bb"
            "\u201c\u201d\u2018\u2019\u2026-\u2013\u2014/%&*+=<>|~^$\\@#")
NUMBER_RUN = re.compile(r"[0-9\u0660-\u0669\u06f0-\u06f9]+"
                        r"(?:[.,:\u066b\u066c][0-9\u0660-\u0669\u06f0-\u06f9]+)*")


def corpus(file=None):
    if file:
        return pathlib.Path(file).read_text(encoding="utf-8")
    sentences = [s for group in (TRAIN, TEST) for items in group.values() for s in items]
    wiki = (HERE / "data" / "cairo-wikipedia.txt").read_text(encoding="utf-8")
    return "\n".join(sentences) + "\n" + CHAT + "\n" + wiki


URLISH = re.compile(r"^(?:https?://|www\.|@\w|#\w)")
#: A word with an internal hyphen or apostrophe, such as ``e-mail``, is one word in both.
HYPHENATED = re.compile(r"^[^\W\d_]+(?:[-'\u2019][^\W\d_]+)+$")


def glued(tokens):
    """Punctuation characters a tokenizer returned inside a longer token.

    A URL or a hashtag carries punctuation by nature and is not counted, for either library.
    """
    total = 0
    for token in tokens:
        if (len(token) == 1 or URLISH.match(token) or HYPHENATED.match(token)
                or NUMBER_RUN.fullmatch(token)):
            continue
        total += sum(1 for char in token if char in PUNCT)
    return total


def number_runs(text):
    """Every number run in the text, found before either tokenizer touched it."""
    return [match.group() for match in NUMBER_RUN.finditer(text)]


def split_numbers(tokens, runs):
    """Number runs that did not survive as one token."""
    produced = set(tokens)
    return sum(1 for run in runs if len(run) > 1 and run not in produced)


def rate(func, text, repeat=3):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        func(text)
        best = min(best, time.perf_counter() - start)
    return best


def main():
    parser = argparse.ArgumentParser(description="tokenizer comparison")
    parser.add_argument("--file", help="a UTF-8 text file to measure instead of the bundled corpus")
    args = parser.parse_args()
    text = corpus(args.file)

    ours = [token.text for token in tokenize(text)]
    theirs = araby.tokenize(text)
    ours_seconds = rate(lambda value: tokenize(value), text)
    theirs_seconds = rate(araby.tokenize, text)

    runs = number_runs(text)
    rows = [
        ("tokens", f"{len(ours):,}", f"{len(theirs):,}"),
        ("punctuation glued to a word", f"{glued(ours):,}", f"{glued(theirs):,}"),
        (f"number runs broken apart (of {len(runs):,})",
         f"{split_numbers(ours, runs):,}", f"{split_numbers(theirs, runs):,}"),
        ("throughput", f"{len(ours) / ours_seconds:,.0f} tokens/s",
         f"{len(theirs) / theirs_seconds:,.0f} tokens/s"),
    ]
    print(f"{len(text):,} characters\n")
    print("| measure | shamy-arabic-nlp | pyarabic |")
    print("| --- | ---: | ---: |")
    for name, a, b in rows:
        print(f"| {name} | {a} | {b} |")
    print("\nMeasured against pyarabic %s." % version("pyarabic"))


if __name__ == "__main__":
    sys.exit(main())
