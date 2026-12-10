"""shamy-arabic-nlp: Arabic normalizer, Arabizi converter, dialect classifier. By Omar Elshamy. MIT."""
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
__version__ = "0.3.0"
__author__ = "Omar Elshamy"
