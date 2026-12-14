"""Arabic text normalization."""
import re
import unicodedata

_PRESENTATION_FORMS = re.compile("[\uFB50-\uFDFF\uFE70-\uFEFF\U0001EE00-\U0001EEFF]")
_INVISIBLE = str.maketrans(
    "", "", "\u200b\u200c\u200e\u200f\ufeff\u061c\u2060\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)
_DIACRITICS = re.compile("[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u08D3-\u08E1\u08E3-\u08FF]")
_TATWEEL = "\u0640"
_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹０１２３４５６７８９", "01234567890123456789" + "0123456789")
_AR_NUMBER_SEPARATORS = str.maketrans({"٫": ".", "٬": ","})
_ALEF = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا"})
_ARABIC_LOOKALIKES = str.maketrans({"ک": "ك", "ی": "ي", "ھ": "ه", "ہ": "ه"})
_PUNCT = str.maketrans({"؟": "?", "،": ",", "؛": ";", "٪": "%"})
# Issue #278: only a run of an Arabic letter collapses. The class holds letters and nothing
# else, so tatweel (U+0640), the harakat (U+064B-U+0652), digits, dots, Latin letters,
# punctuation and emoji are all left as written: "جداااا" -> "جدا", but "coool", "!!!",
# "😀😀😀" and "http://exaaample.com" come back unchanged.
_AR_LETTER = ("\u0620-\u063F\u0641-\u064A\u066E\u066F\u0671-\u06D3\u06D5\u06E5\u06E6"
              "\u06EE\u06EF\u06FA-\u06FC\u06FF\u0750-\u077F\u08A0-\u08B4"
              "\u08B6-\u08C8")
_REPEAT = re.compile("([%s])\\1{2,}" % _AR_LETTER)
_SPACES = re.compile(r"(?:[^\S\r\n]|\r(?!\n))+")

# The steps below are all one-character rewrites or deletions, and none of them feeds a
# later one, so normalize() does them in a single str.translate() pass. The table depends
# on which options are on, so each combination is built once and cached.
_DIACRITIC_RANGES = (
    (0x0610, 0x061A), (0x064B, 0x065F), (0x0670, 0x0670),
    (0x06D6, 0x06ED), (0x08D3, 0x08E1), (0x08E3, 0x08FF),
)
_PRESENTATION_BLOCKS = (
    range(0xFB50, 0xFE00), range(0xFE70, 0xFF00), range(0x1EE00, 0x1EF00),
)
_TABLES: dict = {}


def _build_table(alef: bool, ya: bool, ta_marbuta: bool, digits: bool,
                 punct: bool, diacritics: bool) -> dict:
    table: dict = {}
    table.update(_INVISIBLE)
    if diacritics:
        for low, high in _DIACRITIC_RANGES:
            for code in range(low, high + 1):
                table[code] = None
    table[ord(_TATWEEL)] = None
    table.update(_ARABIC_LOOKALIKES)
    if alef:
        table.update(_ALEF)
    if ya:
        table[ord("\u0649")] = "\u064a"
    if ta_marbuta:
        table[ord("\u0629")] = "\u0647"
    if digits:
        table.update(_AR_DIGITS)
        table.update(_AR_NUMBER_SEPARATORS)
    if punct:
        table.update(_PUNCT)
    # Presentation forms and the Arabic mathematical letters fold to normal letters through
    # NFKC, and the letters NFKC gives back still have to go through the map above. Doing it
    # here keeps normalize() to one str.translate() pass instead of a regex scan plus one.
    for block in _PRESENTATION_BLOCKS:
        for code in block:
            char = chr(code)
            folded = unicodedata.normalize("NFKC", char)
            if folded != char:
                table[code] = folded.translate(table)
    return table


def _table(alef: bool, ya: bool, ta_marbuta: bool, digits: bool,
           punct: bool, diacritics: bool) -> dict:
    key = (alef, ya, ta_marbuta, digits, punct, diacritics)
    table = _TABLES.get(key)
    if table is None:
        table = _TABLES[key] = _build_table(*key)
    return table



def fold_presentation_forms(text: str) -> str:
    """Presentation forms and Arabic mathematical letters to normal Arabic letters.

    Folds U+FB50-U+FDFF and U+FE70-U+FEFF (presentation forms) and U+1EE00-U+1EEFF
    (Arabic mathematical alphabetic symbols), using NFKC.

    Only characters in those ranges change, so digits, separators and other text stay as they are.
    """
    return _PRESENTATION_FORMS.sub(lambda m: unicodedata.normalize("NFKC", m.group(0)), text)


def _check_text(text: object, name: str) -> None:
    if not isinstance(text, str):
        raise TypeError(f"{name}() expects a str, got {type(text).__name__}")


def strip_diacritics(text: str) -> str:
    """Remove tashkeel (harakat, shadda, sukun, dagger alef) and tatweel."""
    _check_text(text, "strip_diacritics")
    return _DIACRITICS.sub("", text).replace(_TATWEEL, "")


def to_ascii_digits(text: str) -> str:
    """Arabic-Indic and Persian digits to 0-9."""
    _check_text(text, "to_ascii_digits")
    return text.translate(_AR_DIGITS)


def squeeze_repeats(text: str, keep: int = 2) -> str:
    """Collapse runs of 3+ identical Arabic letters ('جداااا' -> 'جدا' when keep=1).

    Only a run of an Arabic letter collapses. Digits ('1000'), dots ('...'), Latin letters
    ('coool'), punctuation ('!!!') and emoji are left exactly as they are, and so are tatweel
    and the harakat, which are marks rather than letters (issue #278).

    keep must be at least 1. keep=0 would delete every run of 3 or more characters
    outright, so it raises ValueError. To leave repeats alone, skip the call
    (normalize(repeats=0) does this).
    """
    _check_text(text, "squeeze_repeats")
    if isinstance(keep, bool) or not isinstance(keep, int):
        raise TypeError("keep must be an int, got %r" % (keep,))
    if keep < 1:
        raise ValueError("keep must be >= 1, got %r" % (keep,))
    return _REPEAT.sub(lambda m: m.group(1) * min(keep, len(m.group(0))), text)


def normalize(text: str, *, alef: bool = True, ya: bool = False, ta_marbuta: bool = False,
              digits: bool = True, punct: bool = True, repeats: int = 1,
              diacritics: bool = True) -> str:
    """Normalize Arabic text.

    alef: أ إ آ -> ا          ya: ى -> ي           ta_marbuta: ة -> ه
    digits: ٠-٩ -> 0-9; ٫ ٬ -> . ,    punct: ؟ ، ؛ -> ? , ;
    repeats: collapse 3+ repeated Arabic letters to this many (0 disables); other characters
             are left alone
    Invisible marks are stripped: U+200B, U+200C, U+200E, U+200F, U+FEFF, U+061C (Arabic letter mark),
    U+2060 (word joiner), U+202A-U+202E (bidi embeddings and overrides) and U+2066-U+2069 (bidi isolates).
    U+200D (ZWJ) is kept.
    Defaults are conservative: ya and ta_marbuta are left alone because
    they change meaning in dialects (e.g. Egyptian ة/ه and ى/ي differ in spelling habits).
    """
    _check_text(text, "normalize")
    text = text.translate(_table(alef, ya, ta_marbuta, digits, punct, diacritics))
    if repeats:
        text = squeeze_repeats(text, repeats)
    return _SPACES.sub(" ", text).strip()  # runs of spaces/tabs -> one space; newlines kept
