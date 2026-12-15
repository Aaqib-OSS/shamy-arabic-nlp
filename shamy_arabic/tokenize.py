"""Split Arabic text into tokens and sentences, and keep the offsets.

Every token carries the ``start`` and ``end`` it had in the string you passed in, so
``text[token.start:token.end] == token.text`` always holds. Nothing here rewrites the text:
a token is the slice of the input it came from, diacritics, tatweel and all.

The cases that decide whether a tokenizer is usable on real Arabic text are the ones this
module is built around: the Arabic comma, semicolon, question mark and percent sign are
tokens of their own instead of riding on the word before them, ``3:30`` and ``1,250`` stay
whole, and a word may carry its vowel marks, its tatweel and an internal hyphen or apostrophe.

The core needs nothing but the standard library. Three helpers reach for the rest of the
family when it is installed: :func:`split_clitics` uses shamy-taqsim, :func:`number_value`
uses shamy-arqam and :func:`search_key` uses shamy-huruf. Each one raises an ImportError that
names the extra when it is missing, and nothing in :func:`tokenize` depends on them.

    >>> from shamy_arabic.tokenize import tokenize
    >>> [t.text for t in tokenize("قال: «الكتاب 1,250 جنيه»، الساعة 3:30!")]
    ['قال', ':', '«', 'الكتاب', '1,250', 'جنيه', '»', '،', 'الساعة', '3:30', '!']
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

__all__ = ["Token", "Sentence", "tokenize", "split_sentences", "split_clitics",
           "number_value", "search_key", "SENTENCE_ENDERS", "TOKEN_KINDS"]

#: Punctuation that ends a sentence. The full stop only ends one when it is not inside a
#: number, which the token stream already decides: ``3.30`` is one number token.
SENTENCE_ENDERS = frozenset(".!?\u061f\u061b\u2026\u06d4")
_CLOSING_PUNCT = frozenset("\"'»”’)]}")
_CONTENT_KINDS = frozenset(("word", "number", "emoji", "url", "hashtag", "mention"))

#: Every ``kind`` a :class:`Token` can have.
TOKEN_KINDS = ("word", "number", "punct", "emoji", "url", "hashtag", "mention", "symbol")

_LETTER = r"[^\W\d_]"
_MARK = "\u0610-\u061a\u064b-\u065f\u0670\u06d6-\u06ed\u0640\u08d3-\u08ff\u200d"
_DIGIT = "0-9\u0660-\u0669\u06f0-\u06f9"
_EMOJI = ("\U0001F300-\U0001FAFF\U0001F000-\U0001F0FF\U0001F1E6-\U0001F1FF"
          "\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D")
#: Every character that is punctuation on its own. Escaped one by one so the character
#: class cannot be broken by a bracket or read a hyphen as a range.
_PUNCT_CHARS = ("\u060c\u061b\u061f\u066a\u066b\u066c\u066d\u06d4"   # Arabic marks
                ".,:;!?()[]{}\u00ab\u00bb\u201c\u201d\u2018\u2019\u2026"
                "-\u2013\u2014/%&*+=<>|~^$\\@#")
_PUNCT = "".join(re.escape(char) for char in _PUNCT_CHARS)

_TOKEN_RE = re.compile(
    r"(?P<url>(?:https?://|www\.)[^\s<>\"'\u00ab\u00bb]+)"
    r"|(?P<mention>@[^\W_][\w.]*)"
    r"|(?P<hashtag>#[^\W_]\w*)"
    r"|(?P<number>[" + _DIGIT + r"]+(?:[.,:\u066b\u066c][" + _DIGIT + r"]+)*)"
    r"|(?P<word>" + _LETTER + r"(?:" + _LETTER + r"|[" + _MARK + r"]|['\u2019-](?=" + _LETTER + r"))*)"
    r"|(?P<emoji>(?:[" + _EMOJI + r"](?:\u200d[" + _EMOJI + r"])*)+)"
    r"|(?P<punct>[" + _PUNCT + r"])"
    r"|(?P<space>\s+)"
    r"|(?P<symbol>.)",
    re.DOTALL,
)


@dataclass(frozen=True)
class Token:
    """One token and where it came from.

    ``text[start:end]`` of the original string is ``text``; nothing is normalized.
    """

    text: str
    start: int
    end: int
    kind: str

    @property
    def is_word(self) -> bool:
        return self.kind == "word"

    def __repr__(self) -> str:  # keep doctest output readable
        return f"Token({self.text!r}, {self.start}, {self.end}, {self.kind!r})"


@dataclass(frozen=True)
class Sentence:
    """A run of text between sentence boundaries, trimmed of the whitespace around it."""

    text: str
    start: int
    end: int


def tokenize(text: str) -> List[Token]:
    """Split ``text`` into tokens. Whitespace is not returned.

    Raises TypeError when ``text`` is not a str.
    """
    if not isinstance(text, str):
        raise TypeError(f"tokenize() expects a str, got {type(text).__name__}")
    tokens: List[Token] = []
    for match in _TOKEN_RE.finditer(text):
        kind = match.lastgroup
        if kind in ("space", None):
            continue
        if kind == "symbol":
            kind = "symbol"
        tokens.append(Token(match.group(), match.start(), match.end(), kind))
    return tokens


def _has_content(tokens: List[Token], start: int, end: int) -> bool:
    return any(tokens[k].kind in _CONTENT_KINDS for k in range(start, end + 1))


def split_sentences(text: str) -> List[Sentence]:
    """Split ``text`` into sentences at the Arabic and Latin sentence enders and blank lines.

    Runs of sentence enders (such as ``...`` or ``؟!``) and any closing quote or bracket
    immediately following an ender stay with the preceding sentence. Fragments with no word
    or content token are never emitted on their own.

    A sentence is returned trimmed, and its span indexes the input. An empty string gives no
    sentences. Raises TypeError when ``text`` is not a str.
    """
    if not isinstance(text, str):
        raise TypeError(f"split_sentences() expects a str, got {type(text).__name__}")
    tokens = tokenize(text)
    if not tokens:
        return []

    sentences: List[Sentence] = []
    start_idx: Optional[int] = None
    i = 0
    n = len(tokens)
    while i < n:
        token = tokens[i]
        if start_idx is None:
            start_idx = i
        elif "\n\n" in text[tokens[i - 1].end : token.start]:
            if _has_content(tokens, start_idx, i - 1):
                prev_end = tokens[i - 1].end
                start = tokens[start_idx].start
                sentences.append(Sentence(text[start:prev_end], start, prev_end))
            start_idx = i

        if token.kind == "punct" and token.text in SENTENCE_ENDERS:
            end_idx = i
            while end_idx + 1 < n:
                nxt = tokens[end_idx + 1]
                gap = text[tokens[end_idx].end : nxt.start]
                if "\n\n" in gap:
                    break
                if nxt.kind == "punct" and nxt.text in SENTENCE_ENDERS:
                    end_idx += 1
                    continue
                if nxt.text in _CLOSING_PUNCT and gap == "":
                    end_idx += 1
                    continue
                break
            if _has_content(tokens, start_idx, end_idx):
                start = tokens[start_idx].start
                end = tokens[end_idx].end
                sentences.append(Sentence(text[start:end], start, end))
            start_idx = None
            i = end_idx + 1
            continue

        i += 1

    if start_idx is not None and _has_content(tokens, start_idx, n - 1):
        start = tokens[start_idx].start
        end = tokens[n - 1].end
        sentences.append(Sentence(text[start:end], start, end))
    return sentences


def _require(module: str, extra: str, what: str):
    try:
        return __import__(module)
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImportError(
            f"{what} needs {module}, which is part of the shamy family but not a dependency "
            f"of this package. Install it with: pip install 'shamy-arabic-nlp[{extra}]'"
        ) from exc


def split_clitics(token: Token) -> dict:
    """Peel the prefixes and suffixes off a word token with shamy-taqsim.

    Returns ``{"prefixes": [...], "stem": "...", "suffixes": [...]}``, the shape
    ``shamy_taqsim.segment()`` gives. Only a word token can be split; anything else raises
    ValueError. Needs ``shamy-taqsim``.
    """
    if token.kind != "word":
        raise ValueError(f"split_clitics() expects a word token, got {token.kind!r}")
    taqsim = _require("shamy_taqsim", "tokenize", "split_clitics()")
    return taqsim.segment(token.text)


def number_value(token: Token):
    """The number a number token means, as an int or a float, read by shamy-arqam.

    ``None`` for a token that is not a number or does not represent a
    single numeric value. Needs ``shamy-arqam``.
    """
    if token.kind != "number":
        return None

    arqam = _require("shamy_arqam", "tokenize", "number_value()")
    try:
        return arqam.parse_number(token.text)
    except ValueError:
        return None


def search_key(token: Token) -> str:
    """The key a word token compares and indexes on, built by shamy-huruf.

    Needs ``shamy-huruf``.
    """
    huruf = _require("shamy_huruf", "tokenize", "search_key()")
    return huruf.search_key(token.text)
