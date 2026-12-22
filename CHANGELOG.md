# Changelog

All notable changes to this project are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- `is_arabizi()` counts words spelled with a digit and an apostrophe, as Gulf chat writes غ ظ ض خ
  (`3'areeb`, `6'ahr`, `9'aif`, `7'air`). `arabizi_to_arabic()` already converted them, but
  `is_arabizi()` only looked for a digit directly next to a letter, so `3'areeb` and `il 3'ada`
  returned `False`.
- `arabizi_to_arabic()` keeps a comma inside a number as typed (`1,250`, `5,000,000`, `3,5`)
  instead of converting it to `،` (issue #479).
- `split_sentences()` keeps runs of sentence enders (such as `...` and `؟!`) and a
  trailing closing quote or bracket with the preceding sentence instead of emitting
  punctuation-only fragments (issue #483).
- `predict_dialect()` reads the MSA function words هؤلاء, ولكن and إنه as MSA instead of a
  dialect (issue #69). The seed corpus had no MSA sentence that used them. Measured against
  the previous tree, eleven inputs move and all of them toward MSA: also أنه, أنها, إنها, طالب,
  قال, كان, هم and يكون. No MSA input moves to a dialect. Sentences contributed by assemsabry
  in #478.

### Packaging

- The sdist now carries the tests, the benchmark and its data, the changelog, CONTRIBUTING
  and CITATION.cff, so a reader who builds from source can run the suite and read what
  changed. This needs the next release to reach PyPI; it is written here so it cannot be
  missed when that release is cut.

## [0.4.0] - 2026-12-14

### Changed

- `normalize()` and `squeeze_repeats()` collapse a run of three or more only when the repeated
  character is an Arabic letter (issue #278, option 3). A run of an Arabic letter still collapses
  (`جداااا` -> `جدا`, `هههههه` -> `ه`); these no longer change:
  - `coool` was `col`
  - `!!!` was `!`
  - `😀😀😀` was `😀`
  - `http://exaaample.com` was `http://example.com`
  Tatweel and the harakat are marks rather than letters, so a run of either does not collapse;
  `normalize()` still strips both, which is a separate step.
- `predict_dialect()` keeps the call it always made, `normalize(text, ya=True, repeats=1)`, so it
  gets the narrowed rule rather than a bypass.

### Fixed

- `arabizi_to_arabic()` spells six everyday time and study words instead of transliterating them
  letter by letter: `mosta2bal` is `مستقبل`, `3asr` is `عصر`, `agaza` is `أجازة`, `tarbiya` is
  `تربية`, `moshkela` is `مشكلة` and `marakiz` is `مراكز` (issue #448, contribution from Beehtrix
  in #477).

## [0.3.2] - 2026-12-13

### Fixed

- `arabizi_to_arabic()` spells six everyday Egyptian words instead of transliterating them
  letter by letter: `matba5` is `مطبخ`, `talaga` is `تلاجة`, `ghassala` is `غسالة`,
  `mahatta` is `محطة`, `tazkara` is `تذكرة` and `fostan` is `فستان` (issue #404).
- `arabizi_to_arabic()` spells six everyday words instead of transliterating them letter by
  letter: `mesafer` is `مسافر`, `3asfour` is `عصفور`, `shaghal` is `شغال`, `bahr` is `بحر`,
  `rageel` is `راجل` and `shater` is `شاطر` (issue #353).
- `arabizi_to_arabic()` leaves English words that carry an `x` as typed (`text`, `next`,
  `box`, `max`, `six`), so the one-letter rule from 0.3.1 no longer turns them into Arabic
  (`text` came out `تخت`). Arabizi words with an `x` still convert: `xayr` is `خير`
  (issue #473).


## [0.3.1] - 2026-12-12

### Fixed

- `arabizi_to_arabic()` maps `x` to `خ` instead of `كس`, so one Latin letter no longer
  becomes two Arabic ones: `xayr` is `خير` and `xams` is `خمس`. `xalas` and `mux` also have
  `LEXICON` entries, because the letter rules cannot spell the long alif in `خلاص` or the
  final `مخ` (issue #444, contribution from kasheeesh08).
- The same rule changes English words with an `x` in them: `box` now gives `بوخ`, where it
  gave `بوكس`, and `xbox` gives `خبوخ`. That is what one letter to one letter costs; write
  the loanword in the Arabic spelling you want if it matters.
- Return `None` from `number_value()` for time and version tokens that do not
  represent a single numeric value.

## [0.3.0] - 2026-12-10

### Added
- `tokenize()` splits Arabic text into tokens that carry the offsets they came from, so
  `text[token.start:token.end] == token.text` always holds, with a `kind` of `word`, `number`,
  `punct`, `emoji`, `url`, `hashtag`, `mention` or `symbol`. Arabic punctuation comes back as
  its own token, `3:30` and `1,250` stay whole, and a word keeps its vowel marks and its tatweel.
- `split_sentences()` splits at the Arabic and Latin sentence enders and at blank lines.
- `split_clitics()`, `number_value()` and `search_key()` hand the work to shamy-taqsim,
  shamy-arqam and shamy-huruf instead of reimplementing it. They need the `tokenize` extra; the
  tokenizer itself needs nothing.
- `benchmarks/tokenize_compare.py` measures the tokenizer against pyarabic on 24,338 characters
  of real text (seed corpus, a chat paragraph set, and 20,000 characters of the Arabic Wikipedia
  article "القاهرة", CC BY-SA 4.0, bundled under `benchmarks/data/`). The README carries the
  result, including where we lose: no punctuation glued to a word against pyarabic's 173, no
  number runs broken against its 4, and 2.3x slower per token.

## [0.2.1] - 2026-12-10

### Changed
- `normalize()` does its character rewrites in one `str.translate()` pass instead of six, and
  folds the Arabic presentation forms inside that same pass. It is about 2.5x faster on the same
  text (74,000 to 184,000 short sentences a second on the benchmark machine). The output is
  unchanged: a 30,000-case comparison against 0.2.0 over random Arabic, digit, punctuation,
  invisible and presentation-form text found no difference, and the suite is unchanged.

### Added
- `benchmarks/compare.py` measures `normalize()` and `strip_diacritics()` against the equivalent
  pyarabic calls, and the README section "How it compares" reports what it printed.
### Packaging
- The PyPI page now carries the full trove classifiers (development status, Python 3.8 to 3.13,
  `Typing :: Typed`, Arabic, text processing), a PEP 639 `MIT` license expression, and
  Documentation, Changelog and Issues links, so the sidebar and the links are no longer empty.

### Fixed

- `arabizi_to_arabic()` now collapses doubled Latin consonants to a single Arabic letter instead of writing two copies (`sekka` -> `سكة`, `bakka` -> `بكة`, `dalla` -> `دلة`, `shadda` -> `شدة`, `7agg` -> `حج`), while preserving the two-lam `-llah` spelling (`7amdellah` -> `حمدلله`) and adding `"mohammed": "محمد"` to `LEXICON`, issue #465.
- `arabizi_to_arabic()` now converts `jama3a`, `talib`, `emte7an`, `shughl`, `muwazzaf` and `rayes` to جامعة, طالب, امتحان, شغل, موظف and رئيس (were `جمعة`, `تليب`, `امتحن`, `شوغل`, `مووززف`, `ريس`), issue #453.
- `is_arabizi()` now recognizes Arabic presentation-form letters as Arabic script, so pasted text containing them is not misclassified as Latin-only Arabizi (#441).
- `arabizi_to_arabic()` now converts `feteer`, `ta3meya`, `fetar`, `3asha`, `ghada` and `5obz` to فطير, طعمية, فطار, عشا, غدا and خبز (were `فتير`, `تعمية`, `فتر`, `عشة`, `غدة`, `خوبز`), issue #451.
- `arabizi_to_arabic()` now converts `da2i2a`, `7adsa`, `7ezam`, `talamza`, `masna3` and `do2` to دقيقة, حادثة, حزام, تلامذة, مصنع and ذوق (were `دءيءة`, `حدسة`, `حزم`, `تلمزة`, `مسنع`, `دوء`), issue #450.
- Lexicon entries for `doktor`, `telefon`, `mobile`, `modeer`, `7esab` and `embare7` (were `دوكتور`, `تلفون`, `موبيله`, `مودير`, `حسب`, `امبرح`), issue #454.
- `normalize()` now also strips the Arabic letter mark (`U+061C`), the word joiner (`U+2060`), the bidi embeddings and overrides (`U+202A`-`U+202E`) and the bidi isolates (`U+2066`-`U+2069`), so text pasted with them compares equal to the same text without them. `U+200D` (ZWJ) is still kept, issue #443.
- `arabizi_to_arabic()` reads a word-initial `2` as hamza on alef instead of a bare hamza that cannot start a word, so `2akl` is `أكل` and `2ams` is `أمس` (were `ءكل` and `ءمس`). Mid-word and word-final `2` are unchanged, and qaf words such as `2alb` stay lexicon entries. `2asl` is a lexicon entry for `أصل`, because the letter rules cannot tell ص from س, issue #442.
- Fix `arabizi_to_arabic()` mapping of `x` to `خ` instead of `كس`.
- `arabizi_to_arabic()` reads an apostrophe as a hamza instead of dropping it, so `sa'al` is `سأل` and `shay'` is `شيء` (were `سل` and `شي`); ayn spellings `ma'a` and `'arab` are lexicon entries, issue #439.
- `normalize()` keeps newlines (it used to turn them into spaces, so multi-line text came back as one line). Runs of spaces and tabs still collapse to one space, and the result no longer starts or ends with a newline.
- `normalize()` now folds the Urdu heh goal (U+06C1) to `ه`, as it already did for heh doachashmee (U+06BE).
- README converter examples `5alas` and `8ali` now convert to `خلص` and `غالي` (were `خلس` and `غلي`), and the lexicon has entries for both.
- Lexicon entries for `demagh`, `senan`, `ra2aba`, `batn`, `tabeeb` and `7omma` (were `دمغ`, `سنن`, `رءبة`, `بتن`, `تبيب`, `حوممة`), issue #435.

- `DialectClassifier.load()` now rejects saved models whose counts are not non-negative integers or whose priors are not finite numbers, raising `ValueError` naming the file and the field instead of a `TypeError` later, issue #449.

### Tests

- A test now guards every `LEXICON` entry: the key must be lowercase ASCII and the value trimmed Arabic with no Latin letters, issue #65.

## [0.2.0] - 2026-12-08

This release carries 316 commits since 0.1.4. The Arabizi lexicon grows from 156 to 429 words, the test suite from 64 to 613 tests, and there are five runnable examples instead of one. The public names are unchanged, but what callers get back changes in places: many Arabizi words that used to come out as letter-by-letter transliteration now come out as real words, and `predict_dialect()` now returns `None` for text with no Arabic letter instead of guessing Egyptian.

### Added

- `DialectClassifier.per_class_accuracy()` and `DialectClassifier.confusion()` break held-out results down by true label; `accuracy()` is unchanged (#5).
- Seeded 5,000-input idempotence tests with base Arabic and extended presentation-form/Persian character pools (#142).
- Parameterized end-to-end coverage for Persian digits, lookalike letters and mixed text through `normalize()` (#320).
- Regression test that loading a missing classifier model raises `FileNotFoundError` (#337).
- Parameterized tests that `alef=False` preserves أ, إ and آ while default normalization folds them to ا (#314).
- Regression test that fitting a one-shot generator produces the same classifier labels and scores as fitting a list (#338).
- Added `examples/arabizi_lines.py` to convert a file of Arabizi lines, or stdin, one per line (#321).
- Added edge-case tests for `strip_diacritics()` and `squeeze_repeats()` covering empty input, non-Arabic text, `keep=1` and `keep=3`, a tatweel run and mixed scripts (#312).
- Added a subprocess regression test that runs `examples/quickstart.py` from another directory (#158).
- Added guards that every public `__all__` name exists and that `DIALECTS` keeps its documented order (#156).
- Added a corpus guard that keeps `TRAIN` aligned with `DIALECTS` and at least 20 sentences per label (#157).
- Added `examples/normalize_options.py` to show all normalization switches side by side (#159).
- Added an end-to-end train, save, load and predict example for `DialectClassifier` (#160).
- Added `examples/extend_lexicon.py` to demonstrate a process-local Arabizi lexicon extension (#161).
- Documented `fold_presentation_forms()` in the quick start and API table with a runnable example (#162).
- Added API docstrings for `DialectClassifier.predict()`, `predict_proba()`, `save()` and `load()` (#163).
- Regression coverage that saved models keep Arabic features as readable UTF-8 instead of `\\u` escapes (#165).
- Documented the one-in-four-token threshold and Arabic-letter exclusion used by `is_arabizi()` (#166).
- Arabizi `azay` (Egyptian "how") converts to `ازاي` instead of `ازي` (#257).
- Arabizi `bardo` (Egyptian "also") converts to `برضو` instead of `بردو` (#258).
- Arabizi holiday and wish words and phrases (`kol sana w enta tayeb`, `ramadan kareem`, `el salama`, `ta7iyati`) convert to their standard spelling (#290).
- Arabizi feeling words `za3lan`, `farhan`, `3atshan`, `ga3an`, `na3san` and `mabsoot` keep their long alef or vowel (`زعلان`, `فرحان`, `عطشان`, `جعان`, `نعسان`, `مبسوط`) (#297).
- Regression test for `default_classifier()` cache reuse and sorted dialect labels.
- Regression test that `normalize()` leaves Latin text and emoji untouched, strips Arabic diacritics in mixed Latin/Arabic/emoji text without touching the rest, and returns `''` for empty or whitespace-only input (spaces, newline/tab, no-break space).
- Regression tests for two non-Arabic edge cases in `normalize()`: a run of three or more identical emoji collapses like any other repeat (`😀😀😀` becomes `😀`), and a byte order mark is stripped in any position, so a string of only a mark and spaces normalizes to `''`.
- Regression test that `normalize()` is idempotent: normalizing an already-normalized string is a no-op, including where stripping diacritics exposes a new run of repeated letters.
- Python 3.8-compatible parameter and return annotations for the public `DialectClassifier` methods.
- Added a doctest regression test for the first Python example in README.md.
- Regression coverage for large numbers, decimals, thousands separators, Arabic-Indic digits, and repeat-handling options in `normalize()`.
- `normalize()` folds Persian kaf, Persian yeh and Urdu heh doachashmee to their Arabic counterparts.
- `normalize()` converts the Arabic decimal and thousands separators when digit normalization is enabled; `to_ascii_digits()` remains limited to digit conversion.
- Add six Egyptian Arabizi qaf-word lexicon corrections (#245).
- Direct tests of presentation-form folding for lam-alef and beh, with unchanged plain text and digits (#318).
- Python 3.12 mypy CI job and classifier typing fixes, with no ignored errors (#143; Arabic NLP repository).

### Changed

- The project is now managed with [uv](https://docs.astral.sh/uv/): the test dependency lives in the `dev` group of `[dependency-groups]`, `uv.lock` pins it, and CI runs `uv sync --locked` plus `uv run pytest` on both the Linux matrix and the Windows job. The build backend moved from setuptools to `uv_build`; the published sdist and wheel carry the same files as before, with the licence declared as the SPDX expression `MIT`. The package itself still has no dependencies, and `pip install shamy-arabic-nlp` is unchanged.

### Fixed

- `arabizi_to_arabic()` adds these six words to the lexicon: `2al`, `2asr`, `2anon`, `2erd`, `2albak` and `2adim` read قال, قصر, قانون, قرض, قلبك and قديم (#413).
- `arabizi_to_arabic()` joins a hyphenated definite article to the word after it, so `el-bent` reads البنت instead of ال-بنت (#416).
- `arabizi_to_arabic()` now joins a standalone `el` or `al` to the word after it, so `el bent` reads البنت instead of ال بنت (#414).
- `arabizi_to_arabic()` now converts `sayyara`, `shebak`, `korsy`, `trabeza`, `shanta` and `2alam` to سيارة, شباك, كرسي, ترابيزة, شنطة and قلم (#356).
- `arabizi_to_arabic()` now converts the number and currency words `talata`, `setta`, `tamanya`, `miyya` and `gineh` to تلاتة, ستة, تمانية, مية and جنيه, so `talata gineh` reads تلاتة جنيه (#394).
- `arabizi_to_arabic()` now converts `t3ban`, `gaya`, `mat3am`, `bat3a`, `tmam` and `a5bar` to تعبان, جاية, مطعم, بتاع, تمام and اخبار (#399).
- `arabizi_to_arabic()` now converts `fadi`, `e7sas`, `na2es`, `7alawa`, `sa3ed` and `nazra` to فاضي, احساس, ناقص, حلاوة, ساعد and نظرة (#401).
- `arabizi_to_arabic()` now converts `aswan`, `asyut`, `tanta`, `mansoura`, `alexandria` and `shaware3` to أسوان, أسيوط, طنطا, المنصورة, الإسكندرية and شوارع (#402).
- `arabizi_to_arabic()` now converts `bortogal`, `matbakh`, `ma3rad`, `saydaliya`, `taree2` and `share3` to برتقال, مطبخ, معرض, صيدلية, طريق and شارع (#409).
- `arabizi_to_arabic()` now converts `bab`, `dolab`, `tefl`, `wezara`, `mohandis` and `kwayyes` to باب, دولاب, طفل, وزارة, مهندس and كويس (#410).
- `arabizi_to_arabic()` now converts `2areb`, `wara2a`, `ma2fool`, `3asir` and `tofa7` to قريب, ورقة, مقفول, عصير and تفاح (#357).
- `arabizi_to_arabic()` now converts `maalesh`, `hya`, `ensa`, `so3ban`, `rekhis` and `fatta` to معلش, هي, انسى, صعبان, رخيص and فتة (#385).
- `DialectClassifier.fit()` now raises `TypeError` when a label in the dict form maps to a string instead of a list of sentences, rather than silently training on single letters (#266).
- `to_ascii_digits()` and `normalize()` now convert full-width digits (０-９, U+FF10 to U+FF19) to 0-9, as they already did for Arabic-Indic and Persian digits (#63).
- `predict_dialect()` now reads `هلأ` as Levantine and `اكو` and `ايش` as Gulf, instead of falling back to Egyptian for all three (#80).
- `arabizi_to_arabic()` now converts `sa7eeh`, `sa3at`, `shokolata`, `mo5` and `kobbaya` to صحيح, ساعات, شوكولاتة, مخ and كوباية instead of letter-rule output (#395).
- `arabizi_to_arabic()` now converts the digit spelling `sub7anallah` and the two-word forms `sub7an allah` and `subhan allah` to سبحان الله, completing the spellings in #364.
- `arabizi_to_arabic()` now converts `qahera` and `el qahera` to القاهرة, and `fahem`, `rayeh` and `shoghl` to فاهم, رايح and شغل (#376).
- `arabizi_to_arabic()` now converts `masr` and `misr` to مصر instead of مسر and ميسر (#365).
- `arabizi_to_arabic()` now converts `ustaz` and `ostaz` to استاذ instead of استز (#366).
- `arabizi_to_arabic()` now converts `aiwa` to ايوه, matching `aywa`, instead of يوة (#363).
- `arabizi_to_arabic()` now converts `kitaab` and `fatoora` to كتاب and فاتورة instead of كيتاب and فتورة (#367).
- `arabizi_to_arabic()` now converts `ta3bana`, `ge3an`, `kasalan`, `mabsout`, `z3lan` and `momken` to their real Arabic words (#355).
- `arabizi_to_arabic()` now converts `bismillah` to بسم الله instead of بيسميلله (#239).
- `arabizi_to_arabic()` now converts `roz`, `sokkar`, `qotta`, `sammak`, `salata` and `borto2al` to رز, سكر, قطة, سمك, سلطة and برتقال instead of letter-rule spellings (#354).
- `arabizi_to_arabic()` now converts `sahlan` to سهلا and `jazilan` to جزيلا instead of ending them in ن (#235).
- Reject named labels with no training sentences instead of silently dropping them, preserving empty-dataset behavior (#228).
- `arabizi_to_arabic()` now converts `3arabiyya` and `3arabiya` to عربية instead of a word with extra ي letters (#243).
- `fold_presentation_forms()` and `normalize()` now fold Arabic mathematical alphabetic symbols (U+1EE00-U+1EEFF) to normal Arabic letters (#227).
- `strip_diacritics()` and `normalize()` now remove Arabic Extended-A Quranic vowel marks (U+08D3-U+08E1, U+08E3-U+08FF) (#226).
- Added lexicon entries for common Arabizi spellings of inshallah, mashallah, subhanallah, wallahi, yarab and elhamdulella, which converted to broken words (#288).
- `DialectClassifier.load()` rejects a model whose `priors` keys differ from its `counts` keys with `ValueError` ("not a valid saved DialectClassifier model"), instead of loading it and failing later in `predict()` with `KeyError`.
- Public text functions (`strip_diacritics`, `to_ascii_digits`, `squeeze_repeats`, `normalize`, `is_arabizi`, `arabizi_to_arabic`, `predict_dialect`) now validate that input is a `str` and raise a consistent `TypeError` naming the function and received type (#271).
- `normalize()` now strips invisible direction marks and zero-width characters (`U+200B`, `U+200C`, `U+200E`, `U+200F`, `U+FEFF`) while preserving `U+200D` (ZWJ) (#270).
- `DialectClassifier.__init__()` now rejects `alpha <= 0` with `ValueError` instead of failing later with a math domain error during `scores()`.
- `DialectClassifier.load()` now raises a path-specific `ValueError` when `counts` or any per-label value in it is not a dict.
- `normalize()` and `squeeze_repeats()` no longer collapse an ellipsis: `...` is left alone instead of being squeezed into a single dot. Stretched letters are still collapsed.
- `arabizi_to_arabic()` converts `wa` to `و` instead of `وا`, so `ahlan wa marhaba` gives `اهلا و مرحبا`.
- `arabizi_to_arabic()` converts `beta3t` (بتاعت), `ma4oftsh` (ماشفتش), `fo2eer` (فقير), `tab2a` (طبقة), `ta2reban` (تقريبا) and `ba2olak` (بقولك) via the lexicon (Lexicon batch 26).
- `arabizi_to_arabic()` converts `ketab` (كتاب), `tayeb` (طيب), `mashi` (ماشي), `kaman` (كمان), `shabab` (شباب) and `ta3ban` (تعبان) via the lexicon.
- `arabizi_to_arabic()` converts `7amam` (حمام), `3am` (عام), `m3ak` (معاك), `el7ob` (الحب), `sa7ba` (صحبة) and `elsa3a` (الساعة) via the lexicon (Lexicon batch 25).
- `arabizi_to_arabic()` converts `7ara` (حارة), `gayy` (جاي), `fahma` (فاهمة), `ma3akom` (معاكم), `sagheer` (صغير), `batal` (بطل) via the lexicon (Lexicon batch 23).
- `arabizi_to_arabic()` converts `sa2l` (سأل), `el3esha` (العشا), `sa3edny` (ساعدني), `elqahera` (القاهرة), `so2al` (سؤال), `3aref` (عارف) and `3esha` (عشا) via the lexicon (Lexicon batch 24); `qahera` already gave القاهرة, so the batch kept that.
- `arabizi_to_arabic()` converts `odam` (قدام), `fasolia` (فاصوليا), `ba3den` (بعدين), `lazem` (لازم), `dilwa2ty` (دلوقتي) via the lexicon (Lexicon batch 18).
- `arabizi_to_arabic()` converts `beta3` (بتاع), `noss` (نص), `ma3ya` (معايا), `tany` (تاني), `kolo` (كله), `shay` (شاي) via the lexicon (Lexicon batch 19).
- `arabizi_to_arabic()` converts `sa7be` (صاحبي), `mashy` (ماشي), `tele3` (طلع), `nazel` (نازل), `5od` (خد), `ghaly` (غالي) via the lexicon (Lexicon batch 20).
- `arabizi_to_arabic()` converts `ma3ana` (معانا), `3arfa` (عارفة), `kalam` (كلام), `7asel` (حاصل), `nayem` (نايم), `rayi7` (رايح) via the lexicon (Lexicon batch 21).
- `arabizi_to_arabic()` converts `7ader` (حاضر), `ze3lan` (زعلان), `gam3a` (جامعة), `shar3` (شارع), `talata` (تلاتة), `3ayzeen` (عايزين) via the lexicon (Lexicon batch 22).
- `arabizi_to_arabic()` converts `mama` (ماما), `baba` (بابا), `3ammo` (عمو), `teta` (تيتة) and `mo3alem` (معلم) via the lexicon (Lexicon batch 13); `ostaz` already gave استاذ from the #366 fix, so the batch kept that.
- `arabizi_to_arabic()` converts `shari3` (شارع), `midan` (ميدان), `meshwar` (مشوار), `matar` (مطار), `ghorfa` (غرفة), `barra` (برة) via the lexicon (Lexicon batch 14).
- `arabizi_to_arabic()` converts `cinema` (سينما), `sha3'al` (شغال), `a2al` (أقل), `2adim` (قديم), `nadeef` (نظيف), `so3'ayar` (صغير) via the lexicon (Lexicon batch 15).
- `arabizi_to_arabic()` converts `tawil` (طويل), `rakhees` (رخيص), `ghali` (غالي), `bared` (بارد), `henak` (هناك), `ta2reeban` (تقريبا) via the lexicon (Lexicon batch 16).
- `arabizi_to_arabic()` converts `mish` (مش), `izzay` (ازاي), `eih` (ايه), `ro7t` (رحت), `shoft` (شفت), `batates` (بطاطس) via the lexicon (Lexicon batch 17).
- `arabizi_to_arabic()` maps `nour` to نور instead of النور, so `ya nour` gives `يا نور`; `elnour` still gives النور.
- Removed duplicate `aywa`, `keda` and `kda` keys from `LEXICON`; the values were identical, so conversions are unchanged. A regression test now rejects duplicate keys in the `LEXICON` source.
- `arabizi_to_arabic()` reads the digit `4` as ش instead of dropping it: `m4` gives مش, `4ams` شمس, `4okran` شكراً, `4ab` شاب, `4waya` شوية. Existing `3a4an`/`3ala4an` entries are unchanged.
- `arabizi_to_arabic()` converts `mo7tram` (محترم), `kebdet` (كبدة), `el7amdolellah` (الحمدلله), `3a4an` (عشان), `2a7mar` (أحمر) and `fo2` (فوق) via the lexicon (Lexicon batch 27).
- `arabizi_to_arabic()` converts `7ob` to حب (also `7obi`, `7obak`) instead of حوب; `el7ob` gives الحب.
- `DialectClassifier.predict()`, `predict_proba()` and `scores()` on an unfitted classifier raise `ValueError("classifier is not fitted: call fit() first")` instead of `max() arg is an empty sequence`; behavior after `fit()` is unchanged.
- `predict_dialect()` returns `None` for empty or whitespace-only text instead of `'EGY'`; results for non-blank text are unchanged.
- `predict_dialect()` returns `None` when the text holds no Arabic letter (digits, Latin text, punctuation) instead of `'EGY'`. Arabic text mixed with Latin words or digits still classifies.
- `arabizi_to_arabic()` preserves HTTP(S)/www URLs and common email addresses, including query and fragment punctuation, while converting surrounding Arabizi words.
- `DialectClassifier.load()` now raises a path-specific `ValueError` for malformed JSON or saved models missing `alpha`, `counts`, or `priors`, instead of leaking parsing or key errors.
- `arabizi_to_arabic()` no longer converts `@mentions` and `#hashtags`; a token starting with `@` or `#` is returned unchanged, so the mention or tag keeps working where the text was typed.

### Documentation

- Replace the vague Arabizi digit-letter description with a verified conventions table and explain the ambiguity of `2` (#299).

## [0.1.4] - 2026-12-03

### Added
- Tests for preserving alef forms, digits, punctuation, repeated letters and diacritics when their normalization steps are disabled.

### Fixed
- `normalize()` and `squeeze_repeats()` no longer collapse runs of digits: `normalize("1000")` used to return `"10"` and `normalize("2000000")` returned `"20"`. Repeated letters are still collapsed.
- `DialectClassifier.accuracy()` now returns `0.0` for an empty mapping or iterable instead of raising `ZeroDivisionError`.
- `arabizi_to_arabic()` no longer splits an `el`/`al` article off words whose remainder uses English-only spelling (`ph`, `ck`, or a vowel pair other than `ee oo aa ou ei ai ay`), so `elephant`, `alien` and `election` are converted as ordinary words. `el3eb`, `elkheir` and other Arabizi words keep the article. This is a spelling rule, not a word list, so some English words (for example `alert`) are still read as Arabizi.

### Changed
- `squeeze_repeats(text, keep=0)` now raises `ValueError` instead of silently deleting every run of 3 or more identical characters (`squeeze_repeats("aaab", 0)` used to return `"b"`). `normalize(repeats=0)` is unchanged and still leaves repeats alone.

[0.1.4]: https://github.com/omarelshamy25x/shamy-arabic-nlp/releases/tag/v0.1.4

## [0.1.3] - 2026-12-01

Arabizi lexicon release. No API changes.

### Added
- Lexicon entries `awiy` -> اوي and `masaa` -> مساء, contributed by [@elshamyomar11-source](https://github.com/elshamyomar11-source) in #6.

### Fixed
- `arabizi_to_arabic()` keeps `kter`, `gdn` and `masa` alongside the new `awiy` and `masaa` entries, so `masa el5eer` converts to مساء الخير again. Regression tests for all six spellings.

[0.1.3]: https://github.com/omarelshamy25x/shamy-arabic-nlp/releases/tag/v0.1.3

## [0.1.2] - 2026-12-01

Arabizi quality and metadata release. No API changes.

### Fixed
- `arabizi_to_arabic()` no longer mangles common Egyptian words. Added lexicon entries for `3ayez`/`3ayza`/`3awza`, `a2ol`/`a2olak`, `7aga`/`7agat`, `3ashan`, the pronouns `howa`/`heya`/`homa`/`e7na`, the verbs `raye7`/`gay`/`y2ol`/`2olt`, and the qaf words `2alb`/`2ahwa`.
- A word-final `-a` in an unknown word is now written as ta marbuta (`madrasa` -> `مدرسة`) instead of alef, with an exception list for particles such as `hona`, `bara` and `gowa`.
- Regression tests for all of the above, including the sentence from the README.

### Changed
- README: the `predict_proba()` example now shows the real output, and the limits section explains the `2` = hamza/qaf ambiguity and the ta marbuta rule.
- Project URLs point at the current repository.

[0.1.2]: https://github.com/omarelshamy25x/shamy-arabic-nlp/releases/tag/v0.1.2

## [0.1.1] - 2026-12-01

Documentation and packaging release. No API changes.

### Changed
- README rewritten and now used as the PyPI project description: install from PyPI, quick start, a full API table, accuracy notes and the project's honest limits.
- Added `[project.urls]` (homepage, source, PyPI) and trove classifiers.
- Added a GitHub Actions workflow that runs the test suite on Python 3.8 to 3.13.

[0.1.1]: https://github.com/omarelshamy25x/shamy-arabic-nlp/releases/tag/v0.1.1

## [0.1.0] - 2026-12-01

First public release.

### Added
- `normalize()` with opt-in switches for alef forms, ya, ta marbuta, digits, punctuation, repeated characters and diacritics, plus the `strip_diacritics()`, `to_ascii_digits()` and `squeeze_repeats()` helpers.
- `arabizi_to_arabic()` and `is_arabizi()`: rule based Arabizi (Latin chat Arabic) conversion with a lexicon of common Egyptian, Levantine and Gulf words.
- `DialectClassifier`, a multinomial Naive Bayes baseline over word and character n-grams for MSA, Egyptian, Gulf, Levantine and Maghrebi Arabic, trainable on your own data and serializable to JSON.
- A small original seed corpus (`shamy_arabic/_corpus.py`) and tests for every public function.

[0.1.0]: https://github.com/omarelshamy25x/shamy-arabic-nlp/releases/tag/v0.1.0
