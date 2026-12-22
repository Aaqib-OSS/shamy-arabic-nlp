"""shamy-arabic-nlp: Arabic normalization, Arabizi conversion, and a dialect classifier baseline.

One package for the three things an Arabic text pipeline does before anything else: fold the
spellings a reader ignores, turn Latin chat Arabic (Arabizi) back into Arabic script, and guess
the dialect of a sentence. It also carries a tokenizer whose tokens keep the character offsets
they came from, so a token maps back to the text it was cut from.

    >>> from shamy_arabic import arabizi_to_arabic, normalize
    >>> normalize("\u0645\u064f\u062d\u064e\u0645\u064e\u0651\u062f")
    'محمد'
    >>> arabizi_to_arabic("xalas")
    'خلاص'

By Omar Elshamy. MIT.
"""
from .normalize import normalize, strip_diacritics, to_ascii_digits, squeeze_repeats
from .arabizi import arabizi_to_arabic, is_arabizi
from .dialect import DialectClassifier, default_classifier, predict_dialect, DIALECTS
from .tokenize import (Token, Sentence, tokenize, split_sentences, split_clitics,
                       number_value, search_key, SENTENCE_ENDERS, TOKEN_KINDS)

__all__ = ["normalize", "strip_diacritics", "to_ascii_digits", "squeeze_repeats",
           "arabizi_to_arabic", "is_arabizi", "DialectClassifier", "default_classifier",
           "predict_dialect", "DIALECTS",
           "Token", "Sentence", "tokenize", "split_sentences", "split_clitics", "number_value",
           "search_key", "SENTENCE_ENDERS", "TOKEN_KINDS"]
__version__ = "0.4.0"
__author__ = "Omar Elshamy"
