# shamy-arabic-nlp

[![PyPI version](https://img.shields.io/pypi/v/shamy-arabic-nlp.svg)](https://pypi.org/project/shamy-arabic-nlp/)
[![Python versions](https://img.shields.io/pypi/pyversions/shamy-arabic-nlp.svg)](https://pypi.org/project/shamy-arabic-nlp/)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![tests](https://github.com/omarelshamy25x/shamy-arabic-nlp/actions/workflows/tests.yml/badge.svg)](https://github.com/omarelshamy25x/shamy-arabic-nlp/actions/workflows/tests.yml)
[![API reference](https://img.shields.io/badge/docs-API%20reference-d7613c)](https://omarelshamy25x.github.io/shamy-arabic-nlp/)
[![family hub](https://img.shields.io/badge/docs-family%20hub-555)](https://omarelshamy25x.github.io/shamy/)

Arabic text tools in pure Python: normalization, Arabizi (Latin chat Arabic) to Arabic script, and a trainable dialect classifier baseline. No dependencies, no models to download.

مكتبة بايثون للغة العربية بدون اعتماديات: توحيد النص، تحويل الفرانكو/العربيزي إلى حروف عربية، ونموذج أساسي لتصنيف اللهجة.

```python
>>> from shamy_arabic import normalize, arabizi_to_arabic, predict_dialect
>>> normalize("أَحْمَد جداااا ٣")
'احمد جدا 3'
>>> arabizi_to_arabic("ezayak ya 7abibi")
'ازيك يا حبيبي'
>>> predict_dialect("ازيك يا باشا عامل ايه")
'EGY'
```

## بداية سريعة

```bash
uv add shamy-arabic-nlp    # or: pip install shamy-arabic-nlp
```

```python
>>> from shamy_arabic import normalize, arabizi_to_arabic, predict_dialect
>>> normalize("أَهْلاً بِكُم ١٢٣ جداااا؟")
'اهلا بكم 123 جدا?'
>>> arabizi_to_arabic("ezayak ya 7abibi")
'ازيك يا حبيبي'
>>> predict_dialect("ازيك يا صاحبي عامل ايه")
'EGY'
```

الأولى توحّد النص (تشيل التشكيل وتوحّد الألف وتحوّل الأرقام العربية وتقصّر الحروف المطوّلة). الثانية تحوّل الفرانكو إلى حروف عربية. الثالثة تخمّن اللهجة.

تنبيه: المكتبة نموذج أساسي بسيط (baseline) مدرّب على مجموعة صغيرة، وليست نموذجاً مدرّباً على نطاق واسع، فالنتائج تقريبية خصوصاً مع الجمل القصيرة أو المختلطة.

## What is in here

1. **Normalizer** (`shamy_arabic.normalize`): strips tashkeel and tatweel, unifies alef forms, converts Arabic-Indic and Persian digits to 0-9, maps Arabic punctuation, collapses stretched letters, and squeezes runs of spaces and tabs to a single space. Line breaks inside the text are kept: `\n` and `\r\n` pass through, and a lone `\r` becomes a space. Most rules are keyword arguments you can turn off.
2. **Arabizi to Arabic** (`shamy_arabic.arabizi_to_arabic`): rule based conversion tuned for Egyptian, Levantine and Gulf chat spelling. Handles digraphs (sh kh gh th dh ch), the `el`/`al` definite article, word-final `-a` as ta marbuta (`madrasa` -> `مدرسة`), and a lexicon of common Egyptian, Levantine and Gulf words (`3ayez` -> `عايز`, `a2ol` -> `اقول`, `7aga` -> `حاجة`). `is_arabizi()` tells you whether a string looks like Arabizi at all.

   | Digit | Usually represents | Converter example |
   | --- | --- | --- |
   | 2 | hamza ء, or qaf ق in Egyptian | `a2ol` → `اقول`, `2ahwa` → `قهوة` |
   | 3 | ع | `3ayez` → `عايز` |
   | 5 | خ | `5alas` → `خلص` |
   | 6 | ط | `6ayeb` → `طيب` |
   | 7 | ح | `7aga` → `حاجة` |
   | 8 | غ | `8ali` → `غالي` |
   | 9 | ق | `9alb` → `قلب` |

   These digits stand in for Arabic consonants such as ع خ ح غ ط ق that have no single English-letter equivalent; short vowels are normally unwritten in Arabic script. The digit `2` is ambiguous: letter rules use ء, while the lexicon supplies common qaf spellings.

3. **Dialect classifier** (`shamy_arabic.DialectClassifier`): multinomial Naive Bayes over word and character n-grams for MSA, Egyptian (EGY), Gulf (GLF), Levantine (LEV) and Maghrebi (MAG). Ships with a small seed corpus, trains on your own data in a few lines, and serializes to JSON.
4. **Tokenizer** (`shamy_arabic.tokenize`): splits text into tokens that carry the character
   offsets they came from, and into sentences. Arabic punctuation comes back as its own token,
   `3:30` and `1,250` stay whole, and a word keeps its vowel marks and its tatweel. Three
   helpers hand the rest to the family instead of reimplementing it: `split_clitics()` uses
   shamy-taqsim, `number_value()` uses shamy-arqam, `search_key()` uses shamy-huruf.

## Install

```bash
uv add shamy-arabic-nlp    # or: pip install shamy-arabic-nlp
```

Python 3.8 or newer. No dependencies.

The tokenizer's core needs nothing either. Its three helpers use the rest of the family, which
you install with one extra: `pip install "shamy-arabic-nlp[tokenize]"`.

The other libraries in this family: shamy-huruf (spelling folding), shamy-tashkeel (vowel marks), shamy-tashih (typo repair), shamy-tarqim (punctuation), shamy-taqsim (clitics), shamy-arqam (digits and numbers), shamy-hijri (Umm al-Qura dates), shamy-waqt (relative time), shamy-jadwal (tables).

## Quick start

```python
from shamy_arabic import (
    normalize, strip_diacritics, to_ascii_digits, squeeze_repeats,
    arabizi_to_arabic, is_arabizi,
    DialectClassifier, default_classifier, predict_dialect, DIALECTS,
)
from shamy_arabic.normalize import fold_presentation_forms

normalize("أَحْمَد  إبراهيم آمن؟")        # 'احمد ابراهيم امن?'
normalize("مصرررر ٣")                     # 'مصر 3'
normalize("على", ya=True)                 # 'علي'
normalize("مدرسة", ta_marbuta=True)       # 'مدرسه'
normalize("مدرسة")                        # 'مدرسة'  (left alone by default)

strip_diacritics("مُحَمَّدٌ")              # 'محمد'
to_ascii_digits("٢٠٢٤ و۱۲")                # '2024 و12'
squeeze_repeats("جداااا", 1)               # 'جدا'
fold_presentation_forms("ﻻ ﷲ ﻣﺮﺣﺒﺎ")      # 'لا الله مرحبا' (normalize() calls this too)

arabizi_to_arabic("ana 3ayez a2ol 7aga")  # 'انا عايز اقول حاجة'
arabizi_to_arabic("ahlan, ezayak?")       # 'اهلا، ازيك؟'
is_arabizi("ana 3ayez a2ol 7aga")         # True

predict_dialect("ازيك يا باشا عامل ايه")   # 'EGY'
```

## Examples

Runnable scripts live in [`examples/`](examples/):

- `quickstart.py` — normalize, convert Arabizi, predict a dialect in one pass.
- `normalize_options.py` — every `normalize()` switch side by side on one string.
- `arabizi_lines.py` — convert a file of Arabizi lines (or stdin), one `original -> Arabic` per line.
- `extend_lexicon.py` — add a word to `LEXICON` for the current process.
- `train_and_save.py` — fit a `DialectClassifier`, save it, load it, predict.

Run any of them with `python examples/quickstart.py` from the repo root.

## API

| Name | Signature | What it does |
| --- | --- | --- |
| `normalize` | `(text, *, alef=True, ya=False, ta_marbuta=False, digits=True, punct=True, repeats=1, diacritics=True)` | Full pipeline. `repeats=0` disables collapsing; `ya` and `ta_marbuta` are off because they change meaning in dialects. |
| `strip_diacritics` | `(text)` | Removes harakat, shadda, sukun, dagger alef and tatweel. |
| `to_ascii_digits` | `(text)` | Arabic-Indic and Persian digits to `0-9`. |
| `squeeze_repeats` | `(text, keep=2)` | Collapses runs of 3+ identical characters. |
| `fold_presentation_forms` | `(text)` | Converts Arabic presentation forms to normal letters; import it from `shamy_arabic.normalize`. `normalize()` already calls it. |
| `arabizi_to_arabic` | `(text)` | Converts Arabizi words, leaves Arabic text and numbers alone. |
| `is_arabizi` | `(text)` | Heuristic: Latin letters plus Arabizi digits or known words. |
| `DialectClassifier` | `(alpha=0.3)` | `.fit(data)`, `.predict(text)`, `.predict_proba(text)`, `.accuracy(data)`, `.per_class_accuracy(data)`, `.confusion(data)`, `.save(path)`, `DialectClassifier.load(path)`. `predict`, `predict_proba` and `scores` raise `ValueError` ("classifier is not fitted") before `fit()`. |
| `default_classifier` | `()` | Lazily trained classifier over the built-in corpus. |
| `predict_dialect` | `(text)` | One of `DIALECTS = ("MSA", "EGY", "GLF", "LEV", "MAG")`, or `None` for empty or whitespace-only text. |
| `tokenize` | `(text)` | `list[Token]`, each with `text`, `start`, `end` and `kind` (`word`, `number`, `punct`, `emoji`, `url`, `hashtag`, `mention`, `symbol`). `text[start:end]` is the token, always. Whitespace is skipped. |
| `split_sentences` | `(text)` | `list[Sentence]`, split at `.` `!` `?` `؟` `؛` `…` `۔` and at blank lines, each with `text`, `start` and `end`. |
| `split_clitics` | `(token)` | Prefixes, stem and suffixes of a word token, from shamy-taqsim. Raises `ImportError` naming the extra when it is not installed. |
| `number_value` | `(token)` | The number a number token means, read by shamy-arqam, or `None`. |
| `search_key` | `(token)` | The key a word token compares on, from shamy-huruf. |

`normalize()` applies each step independently. These examples show the exact output
with an option enabled and disabled:

| Option | Default | Input | Enabled | Disabled |
| --- | --- | --- | --- | --- |
| `alef` | `True` | `أحمد` | `احمد` | `أحمد` |
| `ya` | `False` | `على` | `علي` | `على` |
| `ta_marbuta` | `False` | `مدرسة` | `مدرسه` | `مدرسة` |
| `digits` | `True` | `سنة ٢٠٢٦` | `سنة 2026` | `سنة ٢٠٢٦` |
| `punct` | `True` | `أهلاً؟` | `اهلا?` | `اهلا؟` |
| `repeats` | `1` | `جداااا` | `جدا` | `جداااا` (`repeats=0`) |
| `diacritics` | `True` | `مُحَمَّدٌ` | `محمد` | `مُحَمَّدٌ` |

Enabling `ya` or `ta_marbuta` is lossy: it merges letters that can represent
different spellings in dialect text.

### Training on your own data

`fit()` accepts either a dict of `label -> [sentences]` or an iterable of `(text, label)` pairs:

```python
from shamy_arabic import DialectClassifier

clf = DialectClassifier().fit({
    "EGY": ["ازيك يا باشا عامل ايه", "انا رايح الشغل دلوقتي"],
    "GLF": ["شلونك يا طويل العمر", "وين رايح الحين"],
})
clf.predict("شلونك عساك بخير")     # 'GLF'
clf.predict_proba("ازيك")          # {'EGY': 1.0, 'GLF': 0.0}  (sharp on a tiny training set)
clf.save("dialect.model.json")
clf2 = DialectClassifier.load("dialect.model.json")
```

`accuracy()` gives one number. To see which dialects get mixed up, `per_class_accuracy()` and `confusion()` take the same data shapes and break it down by true label:

```python
held_out = {"EGY": ["عامل ايه", "انت رايح فين"], "GLF": ["وين رايح"]}
clf.accuracy(held_out)            # 0.666...
clf.per_class_accuracy(held_out)  # {'EGY': 0.5, 'GLF': 1.0}
clf.confusion(held_out)           # {'EGY': {'EGY': 1, 'GLF': 1}, 'GLF': {'GLF': 1}}
```

`confusion()` maps each true label to the labels it was predicted as; a label that is only in the data (never trained on) still gets a row and scores `0.0`.

For real work, retrain on a proper dataset. MADAR and NADI are the usual starting points; check their licences first.

## Honest limits

- **Arabizi is ambiguous.** Short vowels are not written, so `kitab` could be several words. The digit `2` is both hamza and qaf: the letter rule maps it to `ء`, and the lexicon covers the common qaf words (`a2ol` -> `اقول`, `2alb` -> `قلب`, `2ahwa` -> `قهوة`). Word-final `-a` is treated as ta marbuta, which is right for most nouns (`madrasa` -> `مدرسة`) and wrong for a few particles. The converter leans on a lexicon for common words and on letter rules otherwise: good on common chat words, rough elsewhere. Extend `LEXICON` in `shamy_arabic/arabizi.py` for your own domain.
- **The dialect model is a baseline, not a product.** It is trained on about 100 short sentences written for this repository (`shamy_arabic/_corpus.py`) and tested on 15 held-out ones. High accuracy there does not mean it works on real social media text.
- **The tokenizer does not stem and does not know morphology.** It splits text into tokens and
  nothing more: no roots, no lemmas, no part of speech. tashaphyne and camel-tools do that work
  and this does not pretend to. `split_clitics()` peels the prefixes and suffixes shamy-taqsim
  knows, which is a rule about spelling, not an analysis.
- **The tokenizer is slower than pyarabic's.** It is about 2x slower per token because it
  matches URLs, hashtags, mentions, emoji clusters and numbers before it looks at a word.
- **`x` is read as خ, and English words are left as typed.** The letter rule reads `x` as `خ`,
  which is the common chat spelling (`xayr` -> `خير`, `xams` -> `خمس`). English words that carry
  an `x` stay as written rather than being transliterated (`text`, `next`, `box`, `max`), so an
  Arabizi word with an `x` that is not in `LEXICON` can be left alone too. The lexicon is where
  you fix that for your own domain.
- **Repeat collapsing is for Arabic letters only.** `normalize()` collapses a run of three or more
  only when the repeated character is an Arabic letter: `جداااا` becomes `جدا`, while `coool`,
  `!!!`, `😀😀😀` and a URL stay as written. Emphasis typed by repeating a Latin letter is not
  normalised for you, and neither is a run of tatweel or harakat, which `normalize()` strips
  instead.
- **Normalization is deliberately conservative.** `ya` and `ta_marbuta` are opt-in because Egyptian spelling distinguishes ى/ي and ة/ه in ways that matter for matching.

## How it compares

[pyarabic](https://github.com/linuxscout/pyarabic) is the library most Arabic text work in Python
still reaches for, and it is the honest yardstick. `benchmarks/compare.py` measures the same task
in both, on the machine you run it on:

| task | shamy-arabic-nlp | pyarabic | ratio |
| --- | ---: | ---: | ---: |
| strip diacritics | 591,000/s | 505,000/s | 1.17x |
| unify alef and hamza forms | 243,000/s | 1,104,000/s | 0.22x |
| strip diacritics and unify alef | 184,000/s | 337,000/s | 0.55x |

Measured on a shared container on 2026-12-10; the absolute numbers are that machine's, so read
the ratios and rerun the script for your own, which prints the version of pyarabic it measured
against. pyarabic answers each task with one compiled
regex. `normalize()` does the whole pipeline in one pass, and the pipeline is longer: presentation
forms, invisible marks, the Persian and Urdu look-alikes, digits, punctuation, stretched letters
and runs of spaces. That is why it is about 2x slower than pyarabic's two-step chain on the same
sentence, and faster on the one task the two do identically.

`benchmarks/tokenize_compare.py` does the same for `tokenize()`, on 24,338 characters of real
text: the seed corpus, a chat-style paragraph set, and 20,000 characters of the Arabic
Wikipedia article "القاهرة" (CC BY-SA 4.0, bundled in `benchmarks/data/`).

| measure | shamy-arabic-nlp | pyarabic |
| --- | ---: | ---: |
| tokens | 4,721 | 4,747 |
| punctuation glued to a word | 0 | 173 |
| number runs broken apart (of 84) | 0 | 4 |
| throughput | 558,000 tokens/s | 1,271,000 tokens/s |

pyarabic hands back `'»،'` and `':«'` as tokens, and cuts `1,250` into three. This hands back
the punctuation on its own and keeps the number whole, and it is 2.3x slower for the trouble.
On a chat sentence pyarabic's own output is `['وبعدين','قالّي',':«','الكتاب','ده','مش','بتاعي',
'»،','والساعة','3',':','30','م', ...]`.

What pyarabic has that this does not: stemming, root extraction, morphology, a full orthography
suite, and fifteen years of production use. Reach for it when you need those. Reach for this when
you want the Arabizi converter, the dialect baseline, or the whole normalization pipeline in one
call with no dependencies.

## Development

The project is managed with [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/omarelshamy25x/shamy-arabic-nlp.git
cd shamy-arabic-nlp
uv sync
uv run pytest -q
```

`uv sync` creates `.venv`, installs the package in editable mode and adds the test
dependency (`pytest`) at the version pinned in `uv.lock`. `uv build` produces the
sdist and wheel.

## Contributing

Contributions are welcome, including small ones. You do not need to ask first.

1. Pick an issue labelled [`good first issue`](https://github.com/omarelshamy25x/shamy-arabic-nlp/labels/good%20first%20issue) and comment that you are taking it. One account holds at most three claimed issues at a time; the rest stay open until those are done.
2. Fork the repo, run `uv sync`, then run `uv run pytest`.
3. Make one focused change with a test, and open a pull request that says what it changes and why.

Details are in [CONTRIBUTING.md](CONTRIBUTING.md). Arabic and English are both fine in issues and pull requests. What changed between versions is in [CHANGELOG.md](CHANGELOG.md).


## License

MIT. See [LICENSE](LICENSE). Copyright (c) 2026 Omar Elshamy.
