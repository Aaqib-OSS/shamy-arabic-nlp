"""shamy-arabic-nlp: Arabic normalizer, Arabizi converter, dialect classifier. By Omar Elshamy. MIT."""
from .normalize import normalize, strip_diacritics, to_ascii_digits, squeeze_repeats
from .arabizi import arabizi_to_arabic, is_arabizi
from .dialect import DialectClassifier, default_classifier, predict_dialect, DIALECTS

__all__ = ["normalize", "strip_diacritics", "to_ascii_digits", "squeeze_repeats",
           "arabizi_to_arabic", "is_arabizi", "DialectClassifier", "default_classifier",
           "predict_dialect", "DIALECTS"]
__version__ = "0.2.1"
__author__ = "Omar Elshamy"
