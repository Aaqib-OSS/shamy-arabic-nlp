import doctest
import pathlib
import re
import random
import json
import os
import subprocess
import sys
import pytest
import shamy_arabic
from shamy_arabic import (normalize, strip_diacritics, to_ascii_digits, squeeze_repeats,
                          arabizi_to_arabic, is_arabizi, DialectClassifier, predict_dialect, DIALECTS)
from shamy_arabic._corpus import TRAIN, TEST


@pytest.mark.parametrize("extra", ["", "کیھ" + "".join(chr(c) for c in range(0xFB50, 0xFE00))],
                         ids=["base-pool", "presentation-and-persian"])
def test_normalize_seeded_idempotent(extra):
    rng = random.Random(1)
    pool = "ابتثجحخدذرزسشصضطظعغفقكلمنهويأإآىةًٌٍَُِّْـ٠١٢٣٤٥٦٧٨٩\u200b\u200f ؟،" + extra
    for _ in range(5000):
        text = "".join(rng.choice(pool) for _ in range(rng.randint(0, 12)))
        once = normalize(text)
        assert normalize(once) == once, repr(text)


@pytest.mark.parametrize("data,labels", [
    ({"EGY": [], "GLF": ["شلونك يا طويل العمر"]}, "EGY"),
    ({"LEV": [], "EGY": []}, "EGY, LEV"),
    ({"EGY": iter(()), "GLF": iter(["شلونك يا طويل العمر"])}, "EGY"),
])
def test_fit_empty_labels_are_named(data, labels):
    with pytest.raises(ValueError) as exc:
        DialectClassifier().fit(data)
    assert str(exc.value) == "no sentences for label(s): " + labels


def test_fit_empty_labels_preserves_previous_model():
    classifier = DialectClassifier().fit({"GLF": ["شلونك يا طويل العمر"]})
    before = classifier.scores("شلونك")
    with pytest.raises(ValueError, match="EGY"):
        classifier.fit({"EGY": []})
    assert classifier.labels == ["GLF"]
    assert classifier.scores("شلونك") == before


def test_fit_empty_labels_nonempty_generators_are_consumed_once():
    classifier = DialectClassifier().fit({"GLF": iter(["شلونك يا طويل العمر"])})
    assert classifier.labels == ["GLF"]
    assert classifier.predict("شلونك") == "GLF"
from shamy_arabic.normalize import fold_presentation_forms


@pytest.mark.parametrize("text,expected", [
    ("ﻻ", "لا"),
    ("ﺑ", "ب"),
    ("كتاب hello", "كتاب hello"),
    ("0123 ٠١٢٣ ۰۱۲۳", "0123 ٠١٢٣ ۰۱۲۳"),
])
def test_fold_presentation_forms_direct(text, expected):
    assert fold_presentation_forms(text) == expected


def test_public_names_and_dialect_order():
    assert all(hasattr(shamy_arabic, name) for name in shamy_arabic.__all__)
    assert DIALECTS == ("MSA", "EGY", "GLF", "LEV", "MAG")


def test_strip_diacritics():
    assert strip_diacritics("مُحَمَّدٌ") == "محمد"
    assert strip_diacritics("كـــتاب") == "كتاب"


@pytest.mark.parametrize("text,expected", [
    ("۱۲۳", "123"),
    ("کتاب یوم", "كتاب يوم"),
    ("کتاب ۱۲۳", "كتاب 123"),
])
def test_normalize_persian_digits_and_letters(text, expected):
    assert normalize(text) == expected


def test_strip_diacritics_extended_a_marks():
    # Arabic Extended-A Quranic marks (U+08D3-U+08E1, U+08E3-U+08FF) are removed.
    for mark in ("࣓", "ࣣ", "ࣰ", "ࣱ", "ࣿ"):
        assert strip_diacritics("ب" + mark) == "ب"
    # U+08A0 is a letter and U+08E2 is a format character; both stay.
    assert strip_diacritics("ࢠ") == "ࢠ"
    assert strip_diacritics("ب࣢") == "ب࣢"


@pytest.mark.parametrize("text,expected", [
    ("أحمد", "احمد"),
    ("إيمان", "ايمان"),
    ("آدم", "ادم"),
])
def test_normalize_alef_option(text, expected):
    assert normalize(text, alef=False) == text
    assert normalize(text) == expected

def test_digits_and_repeats():
    assert to_ascii_digits("٢٠٢٤ و۱۲") == "2024 و12"
    assert to_ascii_digits("１２３") == "123"
    assert normalize("رقم ４５６") == "رقم 456"
    assert normalize("رقم ４５６", digits=False) == "رقم ４５６"
    assert squeeze_repeats("جداااا", 1) == "جدا"
    assert squeeze_repeats("هههه", 2) == "هه"

def test_strip_diacritics_edge_cases():
    assert strip_diacritics("") == ""
    assert strip_diacritics("hello") == "hello"
    assert strip_diacritics("ـــ") == ""
    assert strip_diacritics("hello مُحَمَّد 123") == "hello محمد 123"

def test_squeeze_repeats_edge_cases():
    assert squeeze_repeats("", 1) == ""
    assert squeeze_repeats("hello", 1) == "hello"
    assert squeeze_repeats("هههههه", 1) == "ه"
    assert squeeze_repeats("هههههه", 3) == "ههه"
    # Issue #278: a tatweel run is not a run of letters, so it stays as written here;
    # normalize() still strips the tatweel, which is a separate step.
    assert squeeze_repeats("كـــــتاب", 2) == "كـــــتاب"
    assert squeeze_repeats("هههههه hello coool", 2) == "هه hello coool"

def test_squeeze_repeats_short_run_with_large_keep():
    assert squeeze_repeats("aaa", keep=5) == "aaa"
    assert squeeze_repeats("aaa", keep=4) == "aaa"
    assert squeeze_repeats("aaaaaaa", keep=3) == "aaaaaaa"
    assert normalize("aaa", repeats=5) == "aaa"

def test_normalize_arabic_number_separators():
    assert normalize("٣٫١٤ و ١٬٢٣٤") == "3.14 و 1,234"
    assert normalize("٣٫١٤", digits=False) == "٣٫١٤"
    assert to_ascii_digits("٣٫١٤") == "3٫14"

def test_normalize_punctuation_and_digit_switches():
    assert normalize("٣ ؟", digits=False, punct=False) == "٣ ؟"
    assert normalize("٣ ؟") == "3 ?"

def test_normalize_defaults():
    assert normalize("أَحْمَد  إبراهيم آمن؟") == "احمد ابراهيم امن?"
    assert normalize("مصرررر ٣") == "مصر 3"
    assert normalize("على", ya=True) == "علي"
    assert normalize("مدرسة", ta_marbuta=True) == "مدرسه"
    assert normalize("مدرسة") == "مدرسة"


@pytest.mark.parametrize("src,options,expected", [
    ("مدرسة على", {"ya": True, "ta_marbuta": True}, "مدرسه علي"),
    ("ٱلله", {}, "الله"),
])
def test_normalize_ya_and_ta_marbuta_with_alef_wasla(src, options, expected):
    assert normalize(src, **options) == expected

@pytest.mark.parametrize("src,expected", [
    ("کتاب", "كتاب"),
    ("علی", "علي"),
    ("ھذا", "هذا"),
    ("بہ", "به"),
    ("ھذا بہ", "هذا به"),
    ("پگچڤ", "پگچڤ"),
    ("كتاب علي هذا", "كتاب علي هذا"),
])
def test_normalize_persian_urdu_lookalikes(src, expected):
    assert normalize(src) == expected

@pytest.mark.parametrize("options,src,expected", [
    ({"alef": False}, "أحمد", "أحمد"),
    ({"digits": False}, "٣", "٣"),
    ({"punct": False}, "متى؟", "متى؟"),
    ({"repeats": 0}, "جدااااا", "جدااااا"),
    ({"diacritics": False}, "كِــتاب", "كِتاب"),
])
def test_normalize_disabled_steps(options, src, expected):
    assert normalize(src, **options) == expected


@pytest.mark.parametrize("src,expected", [
    ("أَهْلاً ـــ", "اَهْلاً"),
    ("مُحَمَّدٌ", "مُحَمَّدٌ"),
])
def test_normalize_diacritics_false_keeps_tashkeel(src, expected):
    assert normalize(src, diacritics=False) == expected

_NON_ARABIC_AND_BLANK = [
    ("Hello 😀 World", "Hello 😀 World"),
    ("Hello مُحَمَّد 😀", "Hello محمد 😀"),
    ("", ""),
    ("   ", ""),
    ("\n\t", ""),
    ("\u00a0", ""),
]


@pytest.mark.parametrize("src,expected", _NON_ARABIC_AND_BLANK)
def test_normalize_non_arabic_and_blank_input(src, expected):
    assert normalize(src) == expected


@pytest.mark.parametrize("src,expected", [
    ("a \t b\n\n c\u00a0d  ", "a b\n\n c d"),
    (" \t\n\u00a0 ", ""),
    ("\nمرحبا\t", "مرحبا"),
])
def test_normalize_whitespace(src, expected):
    assert normalize(src) == expected


@pytest.mark.parametrize("src", [
    *(src for src, _ in _NON_ARABIC_AND_BLANK),
    "مصرررر ٣",
    "٣٫١٤ و ١٬٢٣٤",
    "كِــتاب",
    "سعر 1000 جنيهههه",
    "مَمَمَم",
])
def test_normalize_is_idempotent(src):
    once = normalize(src)
    assert normalize(once) == once


@pytest.mark.parametrize("src,expected", [
    ("😀", "😀"),
    ("😀😀", "😀😀"),
    ("😀😀😀", "😀😀😀"),
    ("wow 😀😀😀 nice", "wow 😀😀😀 nice"),
    ("😀😁😀", "😀😁😀"),
    ("👍🏽👍🏽👍🏽", "👍🏽👍🏽👍🏽"),
])
def test_normalize_leaves_runs_of_repeated_emoji_alone(src, expected):
    """Issue #278: only a run of an Arabic letter collapses, so an emoji run is untouched."""
    assert normalize(src) == expected


@pytest.mark.parametrize("src,expected", [
    ("\ufeffHello", "Hello"),
    ("a\ufeffb", "ab"),
    ("\ufeff   ", ""),
])
def test_normalize_strips_byte_order_mark(src, expected):
    assert normalize(src) == expected

@pytest.mark.parametrize("src,exp", [
    ("ana", "انا"),
    ("ezayak ya habibi", "ازيك يا حبيبي"),
    ("3arabi", "عربي"),
    ("7abibi", "حبيبي"),
    ("shukran", "شكرا"),
    ("sa7 w mesh kteer", "صح و مش كتير"),
    ("ma3lesh", "معلش"),
    ("el kitab", "الكتاب"),
    ("elkitab", "الكتاب"),
    ("2ahwa", "قهوة"),
    ("mohamed 2024", "محمد 2024"),
    ("7ob", "حب"),
    ("el7ob", "الحب"),
    ("7ara", "حارة"),
    ("gayy", "جاي"),
    ("fahma", "فاهمة"),
    ("ma3akom", "معاكم"),
    ("sagheer", "صغير"),
    ("batal", "بطل"),
    ("sa2l", "سأل"),
    ("el3esha", "العشا"),
    ("sa3edny", "ساعدني"),
    ("elqahera", "القاهرة"),
    ("so2al", "سؤال"),
    ("3aref", "عارف"),
    ("3esha", "عشا"),
    ("ma3ana", "معانا"),
    ("3arfa", "عارفة"),
    ("kalam", "كلام"),
    ("7asel", "حاصل"),
    ("nayem", "نايم"),
    ("rayi7", "رايح"),
    ("7ader", "حاضر"),
    ("ze3lan", "زعلان"),
    ("gam3a", "جامعة"),
    ("shar3", "شارع"),
    ("talata", "تلاتة"),
    ("3ayzeen", "عايزين"),
    ("mo7tram", "محترم"),
    ("kebdet", "كبدة"),
    ("el7amdolellah", "الحمدلله"),
    ("3a4an", "عشان"),
    ("2a7mar", "أحمر"),
    ("fo2", "فوق"),
    ("beta3t", "بتاعت"),
    ("ma4oftsh", "ماشفتش"),
    ("fo2eer", "فقير"),
    ("tab2a", "طبقة"),
    ("ta2reban", "تقريبا"),
    ("ba2olak", "بقولك"),
    ("ketab", "كتاب"),
    ("tayeb", "طيب"),
    ("mashi", "ماشي"),
    ("kaman", "كمان"),
    ("shabab", "شباب"),
    ("ta3ban", "تعبان"),
    ("7amam", "حمام"),
    ("3am", "عام"),
    ("m3ak", "معاك"),
    ("sa7ba", "صحبة"),
    ("elsa3a", "الساعة"),
    ("sa3a", "ساعة"),
    ("alsa3a", "الساعة"),
    ("odam", "قدام"),
    ("fasolia", "فاصوليا"),
    ("ba3den", "بعدين"),
    ("lazem", "لازم"),
    ("dilwa2ty", "دلوقتي"),
    ("beta3", "بتاع"),
    ("noss", "نص"),
    ("ma3ya", "معايا"),
    ("tany", "تاني"),
    ("kolo", "كله"),
    ("shay", "شاي"),
    ("sa7be", "صاحبي"),
    ("mashy", "ماشي"),
    ("tele3", "طلع"),
    ("nazel", "نازل"),
    ("5od", "خد"),
    ("ghaly", "غالي"),
    ("mama", "ماما"),
    ("baba", "بابا"),
    ("3ammo", "عمو"),
    ("teta", "تيتة"),
    ("mo3alem", "معلم"),
    ("shari3", "شارع"),
    ("midan", "ميدان"),
    ("meshwar", "مشوار"),
    ("matar", "مطار"),
    ("ghorfa", "غرفة"),
    ("barra", "برة"),
    ("cinema", "سينما"),
    ("sha3'al", "شغال"),
    ("a2al", "أقل"),
    ("2adim", "قديم"),
    ("nadeef", "نظيف"),
    ("so3'ayar", "صغير"),
    ("tawil", "طويل"),
    ("rakhees", "رخيص"),
    ("ghali", "غالي"),
    ("bared", "بارد"),
    ("henak", "هناك"),
    ("ta2reeban", "تقريبا"),
    ("mish", "مش"),
    ("izzay", "ازاي"),
    ("eih", "ايه"),
    ("ro7t", "رحت"),
    ("shoft", "شفت"),
    ("batates", "بطاطس"),
])
def test_arabizi_cases(src, exp):
    assert arabizi_to_arabic(src) == exp

# The converter-example table in README.md (digit conventions), pinned so docs and code agree.
@pytest.mark.parametrize("src,exp", [
    ("a2ol", "اقول"),
    ("2ahwa", "قهوة"),
    ("3ayez", "عايز"),
    ("5alas", "خلص"),
    ("6ayeb", "طيب"),
    ("7aga", "حاجة"),
    ("8ali", "غالي"),
    ("9alb", "قلب"),
])
def test_arabizi_readme_converter_table(src, exp):
    # Read the digit table from README.md itself, so editing the README row (or the code) fails here.
    readme = pathlib.Path(__file__).resolve().parent.parent / "README.md"
    readme_pairs = dict(re.findall(r"`([^`]+)`\s*→\s*`([^`]+)`", readme.read_text(encoding="utf-8")))
    assert readme_pairs.get(src) == exp, f"README.md shows {readme_pairs.get(src)!r} for {src!r}, expected {exp!r}"
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("nour", "نور"),
    ("ya nour", "يا نور"),
    ("nour nour", "نور نور"),
    ("elnour", "النور"),
])
def test_arabizi_nour_has_no_article(src, exp):
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("ta3bana", "تعبانة"),
    ("ge3an", "جعان"),
    ("kasalan", "كسلان"),
    ("mabsout", "مبسوط"),
    ("z3lan", "زعلان"),
    ("momken", "ممكن"),
])
def test_arabizi_lexicon_batch30_common_words(src, exp):
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("masr", "مصر"),
    ("misr", "مصر"),
])
def test_arabizi_egypt_country_name(src, exp):
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("m4", "مش"),
    ("4ams", "شمس"),
    ("4okran", "شكراً"),
    ("4ab", "شاب"),
    ("4waya", "شوية"),
    ("4wayya", "شوية"),
    ("3a4an", "عشان"),
    ("3ala4an", "عشان"),
    ("ka4f", "كشف"),  # digit 4 outside the lexicon goes through the letter rules
    ("4", "4"),
    ("2024", "2024"),
])
def test_arabizi_digit_4_is_sheen(src, exp):
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("2areeb", "قريب"),
    ("2awi", "قوي"),
    ("mo3allem", "معلم"),
    ("3afwan", "عفوا"),
    ("3azeem", "عظيم"),
    ("3afwan ya 2awi", "عفوا يا قوي"),
])
def test_arabizi_lexicon_batch_5(src, exp):
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("2areb", "قريب"),
    ("wara2a", "ورقة"),
    ("ma2fool", "مقفول"),
    ("3asir", "عصير"),
    ("tofa7", "تفاح"),
])
def test_arabizi_lexicon_batch_32(src, exp):
    """Five everyday words whose qaf, emphatic sad, or long vowels need lexicon entries (issue #357)."""
    assert arabizi_to_arabic(src) == exp


def test_arabizi_digits_letters_and_digraphs():
    out = arabizi_to_arabic("sh5s")
    assert out.startswith("ش") and "خ" in out
    assert "غ" in arabizi_to_arabic("8ali") and "ق" in arabizi_to_arabic("9alb")
    assert "ط" in arabizi_to_arabic("6ayyib")

@pytest.mark.parametrize("src,exp", [
    ("ana 3ayez a2ol 7aga", "انا عايز اقول حاجة"),
    ("3ayez 7aga", "عايز حاجة"),
    ("a2olak", "اقولك"),
    ("howa 3ayez y2ol 7aga", "هو عايز يقول حاجة"),
    ("e7na 3ayezin n2ol 7aga", "احنا عايزين نقول حاجة"),
    ("ana raye7 el madrasa", "انا رايح المدرسة"),
    ("madrasa", "مدرسة"),
    ("el7aga", "الحاجة"),
    ("hona", "هنا"),
    ("hayda", "هيدا"),
    ("3ashan keda", "عشان كده"),
    ("2alb", "قلب"),
])
def test_arabizi_egyptian_words(src, exp):
    """Regression tests for the words the letter rules used to mangle:
    2 as qaf, word-final -a as ta marbuta, and common Egyptian lexicon entries."""
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("mumkin", "ممكن"),
    ("Mumkin", "ممكن"),
    ("lezim", "لازم"),
    ("lessa", "لسه"),
    ("gamed", "جامد"),
    ("so7ba", "صحبة"),
    ("zah2an", "زهقان"),
    ("ana mumkin", "انا ممكن"),
    ("ana lezim", "انا لازم"),
    ("ana lessa", "انا لسه"),
    ("ezay el film gamed", "ازاي الفيلم جامد"),
    ("ana so7ba", "انا صحبة"),
    ("ana zah2an", "انا زهقان"),
])
def test_arabizi_egyptian_words_batch(src, exp):
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("2adeem", "قديم"),
    ("wa2t", "وقت"),
    ("sho2", "شوق"),
    ("2awy", "قوي"),
    ("2adar", "قدر"),
    ("2abl", "قبل"),
])
def test_arabizi_qaf_words_issue_245(src, exp):
    """Regression tests for the Egyptian qaf-word lexicon corrections."""
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("3arf", "عارف"),
    ("3aref", "عارف"),
    ("saba7", "صباح"),
    ("3amel", "عامل"),
])
def test_arabizi_common_egyptian_words_issue_246(src, exp):
    """Regression tests for the common Egyptian words requested in issue #246."""
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src,exp", [
    ("3arabiyya", "عربية"),
    ("3arabiya", "عربية"),
])
def test_arabizi_arabiyya_is_arabia(src, exp):
    """'3arabiyya' and '3arabiya' convert to عربية, not to a word with extra ي (issue #243)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("bardo", "برضو"),
    ("ana bardo 3ayez", "انا برضو عايز"),
])
def test_arabizi_bardo_also(src, exp):
    """'bardo' means 'also' in Egyptian Arabic and is written برضو (issue #258)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("talata", "تلاتة"),
    ("setta", "ستة"),
    ("tamanya", "تمانية"),
    ("miyya", "مية"),
    ("gineh", "جنيه"),
    ("talata gineh", "تلاتة جنيه"),
])
def test_arabizi_egyptian_numbers_394(src, exp):
    """Five Egyptian number words and currency need lexicon entries (issue #394)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("a7la", "احلى"),
    ("ra2i3", "رائع"),
    ("sa3a", "ساعة"),
    ("wa7ed", "واحد"),
    ("delwa2ty", "دلوقتي"),
    ("ana wa7ed 7elw", "انا واحد حلو"),
])
def test_arabizi_lexicon_batch_4(src, exp):
    """Everyday Egyptian/MSA words whose long vowels or hamza need lexicon entries (issue #373)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("sa7eeh", "صحيح"),
    ("sa3at", "ساعات"),
    ("shokolata", "شوكولاتة"),
    ("mo5", "مخ"),
    ("kobbaya", "كوباية"),
])
def test_arabizi_lexicon_batch_10(src, exp):
    """Everyday Egyptian words the letter rules get wrong; standard spellings from issue #395."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("roz", "رز"),
    ("sokkar", "سكر"),
    ("qotta", "قطة"),
    ("sammak", "سمك"),
    ("salata", "سلطة"),
    ("borto2al", "برتقال"),
])
def test_arabizi_common_food_and_animal_words(src, exp):
    """Common words the letter rules converted wrongly now use the real spelling (issue #354)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("inshalla", "ان شاء الله"),
    ("enshalla", "ان شاء الله"),
    ("enshallah", "ان شاء الله"),
    ("mashalla", "ما شاء الله"),
    ("masha2allah", "ما شاء الله"),
    ("subhanallah", "سبحان الله"),
    ("walahi", "والله"),
    ("wallahy", "والله"),
    ("yarab", "يا رب"),
    ("elhamdulella", "الحمد لله"),
    ("ana gay bokra inshalla", "انا جاي بكرة ان شاء الله"),
])
def test_arabizi_religious_phrase_spellings(src, exp):
    """Common Arabizi spellings of religious phrases (issue #288)."""
    assert arabizi_to_arabic(src) == exp


def test_arabizi_bismillah():
    """Issue #239: "bismillah" must give بسم الله, not the letter-rule output بيسميلله."""
    assert arabizi_to_arabic("bismillah") == "بسم الله"


@pytest.mark.parametrize("src,exp", [
    ("ustaz", "استاذ"),
    ("ostaz", "استاذ"),
])
def test_arabizi_title_ustaz(src, exp):
    """Issue #366: "ustaz" and "ostaz" must give استاذ, not the letter-rule output استز."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("za3lan", "زعلان"),
    ("farhan", "فرحان"),
    ("3atshan", "عطشان"),
    ("ga3an", "جعان"),
    ("na3san", "نعسان"),
    ("mabsoot", "مبسوط"),
])
def test_arabizi_feeling_words_keep_alef(src, exp):
    """Feeling words ending in long alef + nun keep the alef and the ta/tah letters (issue #297)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("qahera", "القاهرة"),
    ("el qahera", "القاهرة"),
    ("fahem", "فاهم"),
    ("rayeh", "رايح"),
    ("shoghl", "شغل"),
    ("ana mesh fahem", "انا مش فاهم"),
    ("ana rayeh el shoghl", "انا رايح الشغل"),
])
def test_arabizi_place_and_common_words(src, exp):
    """Cairo and the common words fahem, rayeh and shoghl convert to their standard forms (issue #376)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("sahlan", "سهلا"),
    ("shukran jazilan", "شكرا جزيلا"),
])
def test_arabizi_accusative_greeting_words(src, exp):
    """'sahlan' and 'jazilan' take the accusative alef, not a final nun (issue #235)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("sabah el kheir", "صباح الخير"),
    ("masa2 el kheir", "مساء الخير"),
    ("tesbah 3ala 5er", "تصبح على خير"),
    ("sabah el kheir ya habibi", "صباح الخير يا حبيبي"),
])
def test_arabizi_everyday_greeting_phrases(src, exp):
    """Everyday greeting phrases convert as whole phrases, alone and in a sentence (issue #375)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("azay", "ازاي"),
    ("ana azay", "انا ازاي"),
])
def test_arabizi_azay_how(src, exp):
    """'azay' is Egyptian 'how' and is written ازاي, alone and in a sentence (issue #257)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("maalesh", "معلش"),
    ("hya", "هي"),
    ("ensa", "انسى"),
    ("so3ban", "صعبان"),
    ("rekhis", "رخيص"),
    ("fatta", "فتة"),
])
def test_arabizi_lexicon_batch_6(src, exp):
    """Six common Egyptian words whose long vowels or emphatic letters need lexicon entries (issue #385)."""
    assert arabizi_to_arabic(src) == exp


def test_arabizi_keeps_punctuation_and_arabic():
    assert arabizi_to_arabic("ahlan, ezayak?") == "اهلا، ازيك؟"
    assert arabizi_to_arabic("مرحبا") == "مرحبا"


@pytest.mark.parametrize("src,expected", [
    ("ANA", "انا"),
    ("Enta", "انت"),
    ("EZAYAK", "ازيك"),
    ("ShUkRaN", "شكرا"),
])
def test_arabizi_case_insensitive_lookup(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,exp", [
    ("dakhel", "داخل"),
    ("ta3ban", "تعبان"),
    ("shemal", "شمال"),
    ("sa3b", "صعب"),
    ("sakhn", "ساخن"),
    ("qaddam", "قدام"),
])
def test_arabizi_lexicon_batch_7(src, exp):
    """Six common Egyptian words whose long vowels or emphatic letters need lexicon entries (issue #386)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("fadi", "فاضي"),
    ("e7sas", "احساس"),
    ("na2es", "ناقص"),
    ("7alawa", "حلاوة"),
    ("sa3ed", "ساعد"),
    ("nazra", "نظرة"),
])
def test_arabizi_lexicon_everyday_401(src, exp):
    """Six everyday Egyptian words whose emphatic letters or long vowels need lexicon entries (issue #401)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,expected", [
    ("", ""),
    ("   ", "   "),
    ("ana   enta\n", "انا   انت\n"),
])
def test_arabizi_whitespace(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,exp", [
    ("2ana", "انا"),
    ("gai", "جاي"),
    ("gamda", "جامدة"),
    ("hnak", "هناك"),
])
def test_arabizi_lexicon_batch_8(src, exp):
    """Four common Egyptian words whose glottal stop or long alef need lexicon entries (issue #387)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("t3ban", "تعبان"),
    ("gaya", "جاية"),
    ("mat3am", "مطعم"),
    ("bat3a", "بتاع"),
    ("tmam", "تمام"),
    ("a5bar", "اخبار"),
])
def test_arabizi_lexicon_everyday_399(src, exp):
    """Six everyday Egyptian words whose vowels or emphatic letters need lexicon entries (issue #399)."""
    assert arabizi_to_arabic(src) == exp


def test_is_arabizi_does_not_convert_text_in_presentation_forms():
    assert not is_arabizi("ﻣﺤﻤﺪ 3ayez a2ol")
    assert not is_arabizi("ﻣﺤﻤﺪ")
    assert not is_arabizi("محمد 3ayez a2ol")
    assert is_arabizi("ana 3ayez a2ol 7aga")


def test_is_arabizi():
    assert is_arabizi("ana 3ayez a2ol 7aga")
    assert is_arabizi("ana 7abibi")
    assert is_arabizi("salam 3alaykom")
    assert is_arabizi("ezayak ya habibi")
    assert not is_arabizi("I love 3D movies")
    assert not is_arabizi("H2O is water")
    assert not is_arabizi("Hello how are you doing today")
    assert not is_arabizi("مرحبا")
    assert not is_arabizi("")


@pytest.mark.parametrize("text,expected", [
    ("ana 3ayez aro7", True),
    ("e7na 7anro7 bokra", True),
    ("mesh 3aref leh", True),
    ("2oltelak 5alas", True),
    ("7aga helwa awi", True),
    ("3omri ma ansa", True),
    ("ya 3am enta fein", True),
    ("mabsoot 3ashanak", True),
    ("hello world", False),
    ("12345", False),
    ("version 3.0", False),
    ("مرحبا", False),
    ("ana عربي", False),
    ("room 404", False),
    pytest.param(
        "hello 3alam",
        False,
        marks=pytest.mark.xfail(reason="mixed English and Arabizi is currently a false positive"),
    ),
])
def test_is_arabizi_chat_sentences(text, expected):
    assert is_arabizi(text) is expected


@pytest.mark.parametrize("text,arabic", [
    ("3'areeb", "غريب"),
    ("3'eer", "غير"),
    ("6'ahr", "ظهر"),
    ("9'aif", "ضيف"),
    ("7'air", "خير"),
])
def test_is_arabizi_digit_apostrophe_letters(text, arabic):
    # 3' 6' 9' 7' are the Gulf chat spellings of غ ظ ض خ. The converter already reads
    # them, and is_arabizi() has to see them too.
    assert is_arabizi(text)
    assert arabizi_to_arabic(text) == arabic


@pytest.mark.parametrize("text", ["il 3'ada", "ma 3'eerak", "6'ahri y3awerni"])
def test_is_arabizi_digit_apostrophe_sentences(text):
    assert is_arabizi(text)


@pytest.mark.parametrize("text", ["it's 3'o clock", "I'm 6'2 tall", "room 9'b"])
def test_is_arabizi_digit_apostrophe_needs_three_letters(text):
    assert not is_arabizi(text)

def test_msa_function_words_are_not_read_as_dialect():
    # Issue #69: these classic MSA function words had no MSA sentence in the seed corpus.
    for word in ("هؤلاء", "ولكن", "إنه"):
        assert predict_dialect(word) == "MSA"

def test_classifier_heldout_accuracy():
    clf = DialectClassifier().fit(TRAIN)
    acc = clf.accuracy(TEST)
    print("held-out accuracy", acc)
    assert acc >= 0.8


def test_train_labels_match_public_dialects():
    assert set(TRAIN) == set(DIALECTS)
    assert all(len(TRAIN[label]) >= 20 for label in DIALECTS)


def test_classifier_accuracy_handles_empty_data():
    clf = DialectClassifier().fit(TRAIN)
    assert clf.accuracy({}) == 0.0
    assert clf.accuracy([]) == 0.0
    assert clf.accuracy([("ازيك يا باشا", "EGY")]) == 1.0


def test_accuracy_dict_vs_pairs():
    clf = DialectClassifier().fit({
        "EGY": ["ازيك يا باشا"],
        "GLF": ["شلونك يا طويل العمر"],
    })
    mapping = {"EGY": ["ازيك يا باشا", "شلونك يا طويل العمر"]}
    pairs = [("ازيك يا باشا", "EGY"), ("شلونك يا طويل العمر", "EGY")]

    assert clf.accuracy(mapping) == clf.accuracy(pairs) == 0.5


def test_confusion_and_per_class_accuracy_on_heldout_corpus():
    clf = DialectClassifier().fit(TRAIN)
    matrix = clf.confusion(TEST)
    assert set(matrix) == set(TEST)
    for label, sentences in TEST.items():
        assert sum(matrix[label].values()) == len(sentences)
        assert set(matrix[label]) <= set(DIALECTS)
    per_class = clf.per_class_accuracy(TEST)
    assert set(per_class) == set(TEST)
    for label, row in matrix.items():
        assert per_class[label] == row.get(label, 0) / len(TEST[label])
    correct = sum(row.get(label, 0) for label, row in matrix.items())
    total = sum(len(s) for s in TEST.values())
    assert correct / total == clf.accuracy(TEST)


def test_confusion_dict_vs_pairs_and_unseen_label():
    clf = DialectClassifier().fit({
        "EGY": ["ازيك يا باشا"],
        "GLF": ["شلونك يا طويل العمر"],
    })
    mapping = {
        "EGY": ["ازيك يا باشا", "شلونك يا طويل العمر"],
        "LEV": ["ازيك يا باشا"],
    }
    pairs = [
        ("ازيك يا باشا", "EGY"),
        ("شلونك يا طويل العمر", "EGY"),
        ("ازيك يا باشا", "LEV"),
    ]
    expected = {"EGY": {"EGY": 1, "GLF": 1}, "LEV": {"EGY": 1}}
    assert clf.confusion(mapping) == clf.confusion(pairs) == expected
    # LEV is only in the data: it is reported, scores 0.0 and raises no KeyError.
    assert clf.per_class_accuracy(mapping) == clf.per_class_accuracy(iter(pairs)) == {
        "EGY": 0.5,
        "LEV": 0.0,
    }


def test_confusion_and_per_class_accuracy_handle_empty_data():
    clf = DialectClassifier().fit(TRAIN)
    assert clf.confusion({}) == clf.confusion([]) == {}
    assert clf.per_class_accuracy({}) == clf.per_class_accuracy([]) == {}

def test_classifier_known_sentences():
    assert predict_dialect("ازيك يا باشا عامل ايه النهاردة") == "EGY"
    assert predict_dialect("شو بدك تعمل هلق") == "LEV"
    assert predict_dialect("ابغى اروح الحين وش تبي") == "GLF"
    assert predict_dialect("واش نتا غادي تجي دابا بزاف") == "MAG"
    assert predict_dialect("يجب علينا أن نحافظ على البيئة") == "MSA"

@pytest.mark.parametrize("text", ["", "   ", "\n\t"])
def test_predict_dialect_blank_returns_none(text):
    assert predict_dialect(text) is None

@pytest.mark.parametrize("text", [
    "12345",
    "hello world",
    "\u061f\u061f\u061f",
    "...",
    "\u0661\u0662\u0663",
    "3.14",
    "ok!",
    "\u060c \u061b",
])
def test_predict_dialect_without_arabic_letters_returns_none(text):
    assert predict_dialect(text) is None

@pytest.mark.parametrize("text,expected", [
    ("\u0627\u0632\u064a\u0643 2024", "EGY"),
    ("hello \u064a\u0627 \u0628\u0627\u0634\u0627", "EGY"),
])
def test_predict_dialect_keeps_text_with_arabic_letters(text, expected):
    assert predict_dialect(text) == expected

def test_proba_and_save_load(tmp_path):
    clf = DialectClassifier().fit(TRAIN)
    p = clf.predict_proba("انا مش عارف ايه ده")
    assert abs(sum(p.values()) - 1) < 1e-9 and set(p) == set(DIALECTS)
    f = tmp_path / "m.json"; clf.save(f)
    clf2 = DialectClassifier.load(f)
    assert clf2.predict("ايه الحلاوة دي") == clf.predict("ايه الحلاوة دي")


def test_save_writes_readable_utf8(tmp_path):
    model = DialectClassifier().fit({"EGY": ["ازيك يا باشا"]})
    path = tmp_path / "m.json"
    model.save(path)

    text = path.read_text(encoding="utf-8")
    assert "ازيك" in text
    assert "\\u" not in text

def test_pipeline_arabizi_then_dialect():
    assert predict_dialect(arabizi_to_arabic("ezayak ya basha eh el a5bar")) == "EGY"


def test_quickstart_runs_from_another_directory(tmp_path):
    path = pathlib.Path(__file__).parent.parent / "examples" / "quickstart.py"
    result = subprocess.run(
        [sys.executable, path],
        capture_output=True,
        text=True,
        timeout=60,
        cwd=tmp_path,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stderr
    assert "trained on 4 sentences" in result.stdout


def test_arabizi_lines_example_reads_stdin_and_skips_blank_lines():
    path = pathlib.Path(__file__).parent.parent / "examples" / "arabizi_lines.py"
    result = subprocess.run(
        [sys.executable, path],
        input="ezayak ya 7abibi\n\nshokran\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert result.returncode == 0, result.stderr
    lines = result.stdout.splitlines()
    assert len(lines) == 2, result.stdout
    assert lines[0] == "ezayak ya 7abibi -> ازيك يا حبيبي"


@pytest.mark.parametrize("src,exp", [
    ("kter", "كتير"),
    ("awiy", "اوي"),
    ("gdn", "جدا"),
    ("masa", "مساء"),
    ("masaa", "مساء"),
    ("masa el5eer", "مساء الخير"),
])
def test_arabizi_variants_kept(src, exp):
    """Spellings that must keep working alongside each other.

    awiy and masaa were added by a contributor; kter, gdn and masa were
    accidentally dropped in the same change and are restored here, so the
    greeting "masa el5eer" converts to مساء الخير again.
    """
    assert arabizi_to_arabic(src) == exp


def test_estethmar_word():
    """Word contributed in PR #16."""
    assert arabizi_to_arabic("estethmar") == "استثمار"


def test_names_saad_soad():
    from shamy_arabic import arabizi_to_arabic
    assert arabizi_to_arabic("saad") == "سعد"
    assert arabizi_to_arabic("Saad") == "سعد"
    assert arabizi_to_arabic("soad") == "سعاد"


def test_ta5asous():
    from shamy_arabic import arabizi_to_arabic
    assert arabizi_to_arabic("ta5asous") == "تخصص"


def test_arabizi_wa_conjunction():
    assert arabizi_to_arabic("wa") == "و"
    assert arabizi_to_arabic("ahlan wa marhaba") == "اهلا و مرحبا"
    assert arabizi_to_arabic("ana wa enta") == "انا و انت"


@pytest.mark.parametrize("word", ["elephant", "alien", "election", "alert", "alarm"])
def test_english_words_keep_their_spelling(word):
    """Issue #21: an ordinary English word is not converted.

    Converting it letter by letter starts with alef + lam, which reads as the Arabic
    article, so "elephant" used to come out as "البهنت" and "alien" as "الين".
    """
    assert arabizi_to_arabic(word) == word
    assert arabizi_to_arabic(word.capitalize()) == word.capitalize()


def test_el_al_spelling_heuristic_still_skips_the_article():
    # "ua" follows the allowed "ou" and overlaps with it
    assert arabizi_to_arabic("eloua") == "الوة"


@pytest.mark.parametrize("word,expected", [("el3eb", "العب"), ("elkheir", "الخير")])
def test_el_prefix_kept_for_arabizi_words(word, expected):
    assert arabizi_to_arabic(word) == expected
    assert arabizi_to_arabic(word.replace("el", "al", 1)) == expected


@pytest.mark.parametrize("keep", [0, -1])
def test_squeeze_repeats_rejects_keep_below_one(keep):
    with pytest.raises(ValueError):
        squeeze_repeats("aaab", keep)


def test_normalize_repeats_zero_leaves_repeats_alone():
    assert normalize("مصرررر", repeats=0) == "مصرررر"
    assert squeeze_repeats("aaab", 1) == "aaab"


def test_version_matches_pyproject():
    import pathlib
    import re
    import shamy_arabic

    pyproject = pathlib.Path(__file__).resolve().parents[1] / "pyproject.toml"
    match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"), re.MULTILINE)
    assert match is not None
    assert shamy_arabic.__version__ == match.group(1)


@pytest.mark.parametrize("src,expected", [
    ("1000", "1000"),
    ("2000000", "2000000"),
    ("٢٠٠٠٠٠٠", "2000000"),
    ("999", "999"),
    ("جداااا", "جدا"),
    ("سعر 1000 جنيهههه", "سعر 1000 جنيه"),
])
def test_normalize_keeps_digit_runs(src, expected):
    assert normalize(src) == expected


def test_squeeze_repeats_leaves_digit_runs():
    assert squeeze_repeats("aaa1000", 1) == "aaa1000"
    assert squeeze_repeats("1000", 2) == "1000"


def test_repeats_collapse_only_arabic_letters():
    """Issue #278, option 3: a run collapses only when the repeated character is a letter."""
    # Arabic letters still collapse, which is what the rule exists for.
    assert normalize("جداااا") == "جدا"
    assert normalize("هههههه") == "ه"
    assert normalize("مصرررر") == "مصر"
    # Everything else is left as written.
    assert normalize("coool") == "coool"
    assert normalize("!!!") == "!!!"
    assert normalize("😀😀😀") == "😀😀😀"
    assert normalize("http://exaaample.com") == "http://exaaample.com"
    assert normalize("انتظرررررر ...") == "انتظر ..."


def test_repeats_leave_tatweel_and_the_harakat_alone():
    """Issue #278: tatweel and the harakat are marks, not letters, so their runs do not collapse."""
    assert squeeze_repeats("جـــدا", 1) == "جـــدا"
    assert squeeze_repeats("جدّّّدا", 1) == "جدّّّدا"
    # normalize() still strips the tatweel and the harakat, which is a different step.
    assert normalize("جـــدا") == "جدا"


def test_normalize_keeps_ellipsis():
    assert normalize("wait... ok") == "wait... ok"
    assert normalize("انتظر... تمام") == "انتظر... تمام"
    assert normalize("جداااا...") == "جدا..."
    assert squeeze_repeats("wait... ok", 1) == "wait... ok"


def test_normalize_keeps_newlines():
    assert normalize("سطر اول\nسطر تاني") == "سطر اول\nسطر تاني"
    assert normalize("line one\n\nline two") == "line one\n\nline two"
    assert normalize("a  b\tc") == "a b c"
    assert normalize("  \tpadded \n") == "padded"
    assert normalize("a\r\nb") == "a\r\nb"
    assert normalize("a\rb") == "a b"


@pytest.mark.parametrize("src,exp", [
    ("sa'al", "سأل"),
    ("ra's", "رأس"),
    ("mu'min", "مؤمن"),
    ("ma'a", "مع"),
    ("'arab", "عرب"),
    ("'ana", "أنا"),
    ("shay'", "شيء"),
    ("'amal", "أمل"),
    ("'", ""),
    ("''", ""),
])
def test_arabizi_apostrophe_is_hamza(src, exp):
    """An apostrophe is a hamza (ayn spellings are lexicon entries), issue #439."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("mas'ala", "مسألة"),
    ("mas'uul", "مسؤول"),
    ("bada'", "بدأ"),
    ("qara'", "قرأ"),
    ("lu'lu'", "لؤلؤ"),
    ("mo'tam", "مؤتم"),
    ("bi'r", "بئر"),
    ("ri'a", "رئة"),
    ("be'r", "بئر"),
    ("as'ela", "اسئلة"),
    ("mar'a", "مرأة"),
    ("yas'al", "يسأل"),
])
def test_arabizi_apostrophe_medial_and_vowel_seats(src, exp):
    """Medial apostrophe after a consonant takes a seat instead of bare ء, issue #464."""
    assert arabizi_to_arabic(src) == exp


def test_arabizi_medial_apostrophe_never_emits_bare_hamza():
    """No apostrophe sitting between two letters yields a bare ء inside the word."""
    for left in ("b", "s", "k", "r", "a", "e", "i", "o", "u"):
        for right in ("b", "t", "l", "a", "e", "i", "o", "u"):
            word = f"m{left}'{right}m"
            out = arabizi_to_arabic(word)
            assert "ء" not in out, f"{word!r} -> {out!r} contains bare medial ء"


def test_arabizi_leaves_mentions_and_hashtags():
    assert arabizi_to_arabic("@ahmed7 shof da") == "@ahmed7 شوف ده"
    assert arabizi_to_arabic("#ana_7abibi") == "#ana_7abibi"
    assert arabizi_to_arabic("@user #tag 7abibi") == "@user #tag حبيبي"


@pytest.mark.parametrize("src,expected", [
    ("@ahmed7", "@ahmed7"),
    ("#tag", "#tag"),
    ("mohamed 2024 @mohamed_2024", "محمد 2024 @mohamed_2024"),
])
def test_arabizi_handles_stay_verbatim(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,options,expected", [
    ("10000000", {}, "10000000"),
    ("١٠٠٠٠٠٠٠", {}, "10000000"),
    ("سعر 10000000 جنيه", {}, "سعر 10000000 جنيه"),
    ("جداااا 1000", {}, "جدا 1000"),
    ("3.14", {}, "3.14"),
    ("1,000,000", {}, "1,000,000"),
    ("١٠٠٠٠٠٠٠", {"digits": False}, "١٠٠٠٠٠٠٠"),
    ("٠٠٠٠", {"digits": False}, "٠٠٠٠"),
    ("جداااا 1000", {"repeats": 0}, "جداااا 1000"),
    ("جداااا 1000", {"repeats": 2}, "جداا 1000"),
    ("0000", {"repeats": 0}, "0000"),
    ("0000", {"repeats": 2}, "0000"),
    ("٠٠٠٠", {"digits": False, "repeats": 0}, "٠٠٠٠"),
    ("٠٠٠٠", {"digits": False, "repeats": 2}, "٠٠٠٠"),
    ("3.14 1,000,000", {"repeats": 0}, "3.14 1,000,000"),
    ("3.14 1,000,000", {"repeats": 2}, "3.14 1,000,000"),
])
def test_normalize_preserves_numbers_across_options(src, options, expected):
    assert normalize(src, **options) == expected

@pytest.mark.parametrize("missing_key", ["alpha", "counts", "priors"])
def test_classifier_load_rejects_missing_model_keys(tmp_path, missing_key):
    model = {"alpha": 0.3, "counts": {}, "priors": {}}
    del model[missing_key]
    path = tmp_path / "invalid-model.json"
    path.write_text(json.dumps(model), encoding="utf-8")

    with pytest.raises(ValueError, match=re.escape(str(path))) as exc_info:
        DialectClassifier.load(path)

    assert "not a valid saved DialectClassifier model" in str(exc_info.value)


@pytest.mark.parametrize("contents", ["", "not valid JSON", "{"])
def test_classifier_load_rejects_invalid_json(tmp_path, contents):
    path = tmp_path / "invalid-model.json"
    path.write_text(contents, encoding="utf-8")

    with pytest.raises(ValueError, match=re.escape(str(path))) as exc_info:
        DialectClassifier.load(path)

    assert "not a valid saved DialectClassifier model" in str(exc_info.value)

@pytest.mark.parametrize("src,expected", [
    ("ab3tli email ana@mail.com", "ابعتلي اميل ana@mail.com"),
    ("shof https://example.com/page", "شوف https://example.com/page"),
    ("shof http://example.com:8080/a%20b", "شوف http://example.com:8080/a%20b"),
    ("shof WWW.Example.com/7abibi", "شوف WWW.Example.com/7abibi"),
    ("ana First.Last+tag@sub.example.co.uk", "انا First.Last+tag@sub.example.co.uk"),
    ("ana user_name@my-domain.example, 7abibi?", "انا user_name@my-domain.example، حبيبي؟"),
    ("shof https://example.com/search?q=ana,7abibi&next=a?b#part",
     "شوف https://example.com/search?q=ana,7abibi&next=a?b#part"),
    ("shof https://example.com/?q=a,", "شوف https://example.com/?q=a,"),
    ("shof (https://example.com/page), 7abibi?", "شوف (https://example.com/page)، حبيبي؟"),
    ("shof https://example.com/page?", "شوف https://example.com/page؟"),
    ("ana@mail.com https://example.com/#tag", "ana@mail.com https://example.com/#tag"),
    ("@user #tag 7abibi", "@user #tag حبيبي"),
    ("ahlan, ezayak?", "اهلا، ازيك؟"),
    ("مرحبا,?", "مرحبا,?"),
    ("", ""),
])
def test_arabizi_preserves_links_and_emails(src, expected):
    assert arabizi_to_arabic(src) == expected


def test_normalize_folds_arabic_mathematical_letters():
    assert normalize("\U0001EE00") == "\u0627"
    assert normalize("\U0001EE01") == "\u0628"
    assert normalize("\U0001EEBB") == "\u063a"
    # U+1EE8A has no compatibility mapping, so it is returned unchanged.
    assert normalize("\U0001EE8A") == "\U0001EE8A"
    assert normalize("abc 123") == "abc 123"


def test_normalize_folds_presentation_forms():
    assert normalize("\ufefb") == "\u0644\u0627"
    assert normalize("\ufdf2") == "\u0627\u0644\u0644\u0647"
    assert normalize("\ufee3\ufeae\ufea3\ufe92\ufe8e") == normalize("\u0645\u0631\u062d\u0628\u0627")
    assert normalize("\ufe8d\ufedf\ufeb4\ufefc\ufee1") == "\u0627\u0644\u0633\u0644\u0627\u0645"


@pytest.mark.parametrize("method", ["predict", "predict_proba", "scores"])
def test_unfitted_classifier_raises_not_fitted(method):
    with pytest.raises(ValueError, match="not fitted"):
        getattr(DialectClassifier(), method)("\u0645\u0631\u062d\u0628\u0627")


@pytest.mark.parametrize("data", [{}, []])
def test_fit_empty_data_keeps_classifier_unfitted(data):
    classifier = DialectClassifier().fit(data)

    with pytest.raises(ValueError, match="not fitted"):
        classifier.predict("\u0645\u0631\u062d\u0628\u0627")


def test_default_classifier_cached():
    from shamy_arabic import default_classifier

    classifier = default_classifier()
    assert default_classifier() is classifier
    assert classifier.labels == sorted(DIALECTS)


def test_default_classifier_still_predicts_after_unfitted_check():
    from shamy_arabic import default_classifier
    assert default_classifier().predict("\u0627\u0632\u064a\u0643 \u064a\u0627 \u0628\u0627\u0634\u0627 \u0639\u0627\u0645\u0644 \u0627\u064a\u0647") in DIALECTS


def test_lexicon_source_has_no_duplicate_keys():
    import ast, collections
    import shamy_arabic.arabizi as mod
    with open(mod.__file__, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    dicts = [n.value for n in tree.body
             if isinstance(n, (ast.Assign, ast.AnnAssign))
             and any(isinstance(t, ast.Name) and t.id == "LEXICON"
                     for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))
             and isinstance(n.value, ast.Dict)]
    assert len(dicts) == 1
    keys = [k.value for k in dicts[0].keys if isinstance(k, ast.Constant)]
    dupes = sorted(k for k, c in collections.Counter(keys).items() if c > 1)
    assert not dupes, "duplicate LEXICON keys: %s" % dupes


@pytest.mark.parametrize("name", [
    "__init__", "fit", "scores", "predict_proba", "predict", "accuracy", "save", "load",
    "confusion", "per_class_accuracy",
])
def test_classifier_public_annotations_resolve(name):
    import inspect
    from typing import get_type_hints

    method = getattr(DialectClassifier, name)
    hints = get_type_hints(method)
    assert "return" in hints
    for parameter in inspect.signature(method).parameters.values():
        if parameter.name not in ("self", "cls"):
            assert parameter.name in hints


def test_classifier_fit_annotations_match_supported_inputs():
    from typing import Dict, Iterable, Tuple, Union, get_type_hints

    data_type = Union[Dict[str, Iterable[str]], Iterable[Tuple[str, str]]]
    assert get_type_hints(DialectClassifier.fit)["data"] == data_type
    assert get_type_hints(DialectClassifier.fit)["return"] is DialectClassifier
    assert get_type_hints(DialectClassifier.accuracy)["data"] == data_type
    for data in ({"MSA": ["مرحبا"]}, iter([("مرحبا", "MSA")])):
        classifier = DialectClassifier()
        assert classifier.fit(data) is classifier
        assert classifier.accuracy([("مرحبا", "MSA")]) == 1.0
def test_the_docstring_examples_run():
    """The package docstring is the API reference's front page; its examples have to run."""
    import shamy_arabic

    assert doctest.testmod(shamy_arabic).failed == 0


def test_readme_python_example_doctest():
    readme_path = pathlib.Path(__file__).resolve().parents[1] / "README.md"
    readme_text = readme_path.read_text(encoding="utf-8")

    match = re.search(
        r"```python[ \t]*\r?\n(.*?)\r?\n```",
        readme_text,
        re.DOTALL,
    )
    assert match is not None, "README.md has no Python code block"

    test = doctest.DocTestParser().get_doctest(
        match.group(1),
        globs={},
        name="README.md",
        filename=str(readme_path),
        lineno=0,
    )

    runner = doctest.DocTestRunner()
    result = runner.run(test)

    assert result.attempted > 0, "README Python block contains no doctest examples"
    assert result.failed == 0, "README Python examples do not match expected output"


def test_every_public_name_has_a_docstring():
    import shamy_arabic
    missing = [
        name for name in shamy_arabic.__all__
        if callable(getattr(shamy_arabic, name))
        and not (getattr(shamy_arabic, name).__doc__ or "").strip()
    ]
    assert not missing, f"public names without a docstring: {missing}"


@pytest.mark.parametrize("arabizi", [
    "el7amdulillah",
    "al7amdulillah",
    "el7amdulellah",
    "hamdella",
])
def test_arabizi_alhamdulillah_variants(arabizi):
    from shamy_arabic import arabizi_to_arabic
    assert arabizi_to_arabic(arabizi) == "الحمد لله"
    assert "الحمد لله" in arabizi_to_arabic(f"ana tamam {arabizi} shukran")


@pytest.mark.parametrize("bad_alpha", [0, -1, -0.5])
def test_classifier_rejects_non_positive_alpha(bad_alpha):
    with pytest.raises(ValueError, match="alpha"):
        DialectClassifier(alpha=bad_alpha)


def test_classifier_default_alpha():
    assert DialectClassifier().alpha == 0.3


@pytest.mark.parametrize("bad_counts", [[1, 2], "not-a-dict", {"EGY": [1, 2]}])
def test_classifier_load_rejects_bad_counts(tmp_path, bad_counts):
    path = tmp_path / "bad-counts-model.json"
    path.write_text(json.dumps({"alpha": 0.3, "counts": bad_counts, "priors": {}}), encoding="utf-8")

    with pytest.raises(ValueError, match="not a valid saved"):
        DialectClassifier.load(path)


@pytest.mark.parametrize("priors", [
    {"EGY": -0.69},                          # missing GLF
    {"EGY": -0.69, "GLF": -0.69, "LEV": -1.0},  # extra LEV with no counts
])
def test_classifier_load_rejects_priors_mismatch(tmp_path, priors):
    counts = {"EGY": {"w:ازيك": 1}, "GLF": {"w:شلونك": 1}}
    path = tmp_path / "priors-mismatch-model.json"
    path.write_text(json.dumps({"alpha": 0.3, "counts": counts, "priors": priors}), encoding="utf-8")

    with pytest.raises(ValueError, match="not a valid saved"):
        DialectClassifier.load(path)


@pytest.mark.parametrize("bad_count", ["5", 1.5, True, -1])
def test_classifier_load_rejects_non_count_values(tmp_path, bad_count):
    counts = {"EGY": {"w:ازيك": 1, "w:عامل": bad_count}}
    priors = {"EGY": -0.69}
    path = tmp_path / "bad-count-value-model.json"
    path.write_text(json.dumps({"alpha": 0.3, "counts": counts, "priors": priors}), encoding="utf-8")

    with pytest.raises(ValueError, match=re.escape(str(path))) as exc_info:
        DialectClassifier.load(path)

    message = str(exc_info.value)
    assert "not a valid saved DialectClassifier model" in message
    assert "counts" in message


@pytest.mark.parametrize("bad_prior", ["oops", None, True, float("inf"), float("nan")])
def test_classifier_load_rejects_non_numeric_priors(tmp_path, bad_prior):
    counts = {"EGY": {"w:ازيك": 1}}
    priors = {"EGY": bad_prior}
    path = tmp_path / "bad-prior-value-model.json"
    path.write_text(json.dumps({"alpha": 0.3, "counts": counts, "priors": priors}), encoding="utf-8")

    with pytest.raises(ValueError, match=re.escape(str(path))) as exc_info:
        DialectClassifier.load(path)

    message = str(exc_info.value)
    assert "not a valid saved DialectClassifier model" in message
    assert "priors" in message


def test_classifier_load_round_trip_after_validation(tmp_path):
    clf = DialectClassifier().fit(TRAIN)
    path = tmp_path / "valid-model.json"
    clf.save(path)

    loaded = DialectClassifier.load(path)

    assert loaded.labels == clf.labels
    assert loaded.counts == clf.counts
    assert loaded.priors == clf.priors
    text = "ازيك يا صاحبي"
    assert loaded.predict(text) == clf.predict(text)


@pytest.mark.parametrize("bad_keep", [1.5, True, "2"])
def test_squeeze_repeats_rejects_non_int_keep(bad_keep):
    with pytest.raises(TypeError, match="keep must be an int"):
        squeeze_repeats("aaaa", keep=bad_keep)


def test_squeeze_repeats_keeps_valid_int():
    assert squeeze_repeats("aaaa", keep=2) == "aaaa"


@pytest.mark.parametrize("bad_alpha", [float("nan"), float("inf"), float("-inf")])
def test_classifier_rejects_non_finite_alpha(bad_alpha):
    with pytest.raises(ValueError, match="alpha must be > 0"):
        DialectClassifier(alpha=bad_alpha)


def test_classifier_valid_alpha_works():
    clf = DialectClassifier(alpha=0.3).fit({"EGY": ["ازيك"], "MSA": ["كيف"]})
    assert clf.predict("ازيك") == "EGY"


def test_dialect_features_strip_surrounding_punctuation():
    from shamy_arabic.dialect import _features

    feats = _features("انا بحبك جدا!!")
    assert "w:جدا" in feats
    assert "w:جدا!!" not in feats
    assert "c:!!" not in feats
    assert "c:!$" not in feats
    assert "c:!!$" not in feats
    assert _features("انا بحبك جدا!!") == _features("انا بحبك جدا")
    assert _features("!!! ؟؟؟") == []
    assert _features("جدا") == [
        "w:جدا",
        "c:^ج", "c:جد", "c:دا", "c:ا$",
        "c:^جد", "c:جدا", "c:دا$",
        "c:^جدا", "c:جدا$",
    ]


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("أهلا\u200f بكم", "اهلا بكم"),
        ("أهلا\u200e بكم", "اهلا بكم"),
        ("كلمة\u200cكلمة", "كلمةكلمة"),
        ("كلمة\u200bكلمة", "كلمةكلمة"),
        ("\ufeffأهلا بكم", "اهلا بكم"),
    ],
)
def test_normalize_strips_invisible_marks(raw, expected):
    assert normalize(raw) == expected


@pytest.mark.parametrize(
    "mark",
    [
        "؜",
        "⁠",
        "‪", "‫", "‬", "‭", "‮",
        "⁦", "⁧", "⁨", "⁩",
    ],
    ids=lambda mark: "U+%04X" % ord(mark),
)
def test_normalize_strips_bidi_controls_and_word_joiner_issue_443(mark):
    assert normalize(mark + "مرحبا") == "مرحبا"
    assert normalize("كلمة" + mark + "كلمة") == "كلمةكلمة"
    assert normalize(mark + "abc" + mark) == "abc"


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("؜مرحبا", "مرحبا"),
        ("⁦abc⁩", "abc"),
        ("‫مرحبا‬", "مرحبا"),
        ("⁠بنت", "بنت"),
        ("‫كلمة‍كلمة‬", "كلمة‍كلمة"),
    ],
)
def test_normalize_issue_443_examples_and_zwj_next_to_controls(raw, expected):
    assert normalize(raw) == expected


def test_normalize_keeps_zero_width_joiner():
    assert normalize("كلمة\u200dكلمة") == "كلمة\u200dكلمة"


@pytest.mark.parametrize(
    "fn_name",
    [
        "strip_diacritics",
        "to_ascii_digits",
        "squeeze_repeats",
        "normalize",
        "is_arabizi",
        "arabizi_to_arabic",
        "predict_dialect",
    ],
)
@pytest.mark.parametrize("bad_input,expected_type", [(None, "NoneType"), (5, "int")])
def test_public_text_functions_reject_non_str(fn_name, bad_input, expected_type):
    import shamy_arabic

    fn = getattr(shamy_arabic, fn_name)
    with pytest.raises(TypeError, match=rf"{fn_name}\(\) expects a str, got {expected_type}"):
        fn(bad_input)


@pytest.mark.parametrize("word,expected", [
    ("iskandariya", "اسكندرية"),
])
def test_arabizi_iskandariya(word, expected):
    assert arabizi_to_arabic(word) == expected
    assert arabizi_to_arabic(f"ana raye7 {word} bokra") == f"انا رايح {expected} بكرة"


@pytest.mark.parametrize("word,expected", [
    ("gay3an", "جعان"),
    ("wi7sha", "وحشة"),
])
def test_arabizi_gay3an_and_wi7sha(word, expected):
    assert arabizi_to_arabic(word) == expected
    assert expected in arabizi_to_arabic(f"ana {word} awi")


@pytest.mark.parametrize("word,expected", [
    ("3shan", "عشان"),
    ("khalas", "خلاص"),
    ("ezzay", "ازاي"),
    ("ta7iya", "تحية"),
    ("salama", "سلامة"),
    ("sha3er", "شاعر"),
])
def test_arabizi_lexicon_batch_3(word, expected):
    assert arabizi_to_arabic(word) == expected
    assert expected in arabizi_to_arabic(f"ana {word} tamam")


@pytest.mark.parametrize("src,expected", [
    # Issue #444: x is the chat spelling of خ, one letter in and one letter out. The two words
    # below also need a LEXICON entry, because the letter rules cannot spell their long vowels.
    ("xalas", "خلاص"),
    ("xayr", "خير"),
    ("xams", "خمس"),
    ("mux", "مخ"),
    ("x", "خ"),
])
def test_arabizi_x_transliteration(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("word", ["box", "text", "next", "max", "six", "example", "xbox"])
def test_english_words_with_an_x_are_left_as_typed(word):
    """Issue #473: the x letter rule is for Arabizi, not for English words carrying an x."""
    assert arabizi_to_arabic(word) == word


@pytest.mark.parametrize("src,expected", [
    ("kol sana w enta tayeb", "كل سنة و انت طيب"),
    ("ramadan kareem", "رمضان كريم"),
    ("7amdellah 3ala el salama", "حمدلله على السلامة"),
    ("ta7iyati", "تحياتي"),
    ("kol", "كل"),
    ("sana", "سنة"),
    ("tayeb", "طيب"),
    ("ramadan", "رمضان"),
    ("salama", "سلامة"),
    ("3eed sa3eed", "عيد سعيد"),
    ("mabrouk", "مبروك"),
])


def test_arabizi_holiday_and_wish_phrases(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,expected", [
    # A phrase inside a URL, handle, hashtag, email address or longer word is not converted.
    ("https://ex.com/kol sana", "https://ex.com/kol سنة"),
    ("www.ex.com/ramadan kareem", "www.ex.com/ramadan كريم"),
    ("@kol sana", "@kol سنة"),
    ("#ramadan_kareem", "#ramadan_kareem"),
    ("mail kol@x.com sana", "ميل kol@x.com سنة"),
    ("xramadan kareem", "خرمدن كريم"),
    ("ramadan kareemo", "رمضان كريمو"),
    # Punctuation after a phrase is a word boundary, so the phrase still converts.
    ("ramadan kareem!", "رمضان كريم!"),
])
def test_arabizi_holiday_phrase_boundaries(src, expected):
    assert arabizi_to_arabic(src) == expected


def test_classifier_fit_generator():
    pairs = [("ازيك يا باشا", "EGY"), ("شلونك يا طويل العمر", "GLF")]
    from_list = DialectClassifier().fit(pairs)
    from_generator = DialectClassifier().fit((pair for pair in pairs))

    assert from_generator.labels == from_list.labels == ["EGY", "GLF"]
    assert from_generator.scores("ازيك") == from_list.scores("ازيك")


def test_classifier_load_missing(tmp_path):
    with pytest.raises(FileNotFoundError):
        DialectClassifier.load(tmp_path / "missing.json")


@pytest.mark.parametrize("src,expected", [
    ("kitaab", "كتاب"),
    ("fatoora", "فاتورة"),
    ("ana 3ayez kitaab", "انا عايز كتاب"),
    ("3ayez fatoora", "عايز فاتورة"),
])
def test_arabizi_doubled_vowel_words_keep_the_long_vowel(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,expected", [
    ("sekka", "سكة"),
    ("bakka", "بكة"),
    ("dalla", "دلة"),
    ("shadda", "شدة"),
    ("7agg", "حج"),
    ("mohammed", "محمد"),
])
def test_arabizi_doubled_consonant_writes_one_arabic_letter(src, expected):
    """A doubled Latin consonant collapses to one Arabic letter, issue #465."""
    assert arabizi_to_arabic(src) == expected


def test_arabizi_aiwa_and_aywa_both_mean_aywa_yes():
    assert arabizi_to_arabic("aiwa") == "ايوه"
    assert arabizi_to_arabic("aywa") == "ايوه"


@pytest.mark.parametrize("src,expected", [
    ("subhanallah", "سبحان الله"),
    ("sub7anallah", "سبحان الله"),
    ("sub7an allah", "سبحان الله"),
    ("subhan allah", "سبحان الله"),
    ("ana 3ayez a2ol sub7anallah", "انا عايز اقول سبحان الله"),
    ("sub7an allah 3ala kol 7aga", "سبحان الله على كل حاجة"),
])
def test_arabizi_subhanallah_spellings(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,expected", [
    ("el bent", "البنت"),
    ("el madrasa", "المدرسة"),
    ("el 7aga", "الحاجة"),
    ("el walad", "الولد"),
    ("el beit", "البيت"),
    ("el 2alb", "القلب"),
    ("el", "ال"),
    ("el 3", "ال 3"),
])
def test_arabizi_definite_article_joins_the_next_word(src, expected):
    assert arabizi_to_arabic(src) == expected


@pytest.mark.parametrize("src,expected", [
    ("el-bent", "البنت"),
    ("al-7aga", "الحاجة"),
    ("el-2alb", "القلب"),
    ("ana raye7 el-madrasa", "انا رايح المدرسة"),
    ("el-bent w el-walad", "البنت و الولد"),
    ("el -", "ال -"),
])
def test_arabizi_hyphenated_article_joins_the_next_word(src, expected):
    """A hyphen between the article and the word joins like a space (issue #416)."""
    assert arabizi_to_arabic(src) == expected


def test_predict_dialect_levantine_and_gulf_cue_words():
    # Issue #80. Sources: Wiktionary, هلأ (North and South Levantine Arabic, "now") and
    # "there is" (Iraqi Arabic أكو); ايش is the Hijazi/Gulf "what", not the Egyptian ايه.
    assert predict_dialect("هلأ") == "LEV"
    assert predict_dialect("اكو") == "GLF"
    assert predict_dialect("ايش") in ("LEV", "GLF")
    assert predict_dialect("ايش") != "EGY"


@pytest.mark.parametrize("value", ["ازيك", "", b"abc"])
def test_fit_rejects_a_string_value_in_the_dict_form(value):
    with pytest.raises(TypeError, match="list of sentences"):
        DialectClassifier().fit({"EGY": value})


def test_fit_string_value_preserves_previous_model():
    classifier = DialectClassifier().fit({"GLF": ["شلونك يا طويل العمر"]})
    before = classifier.scores("شلونك")
    with pytest.raises(TypeError):
        classifier.fit({"EGY": "ازيك"})
    assert classifier.labels == ["GLF"]
    assert classifier.scores("شلونك") == before


def test_fit_list_value_still_works():
    classifier = DialectClassifier().fit({"EGY": ["ازيك"], "MSA": ["كيف"]})
    assert classifier.labels == ["EGY", "MSA"]
    assert classifier.predict("ازيك") == "EGY"


@pytest.mark.parametrize("arabizi,expected", [
    ("aswan", "أسوان"),
    ("asyut", "أسيوط"),
    ("tanta", "طنطا"),
    ("mansoura", "المنصورة"),
    ("alexandria", "الإسكندرية"),
    ("shaware3", "شوارع"),
])
def test_arabizi_lexicon_batch_9(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected


@pytest.mark.parametrize("arabizi,expected", [
    ("matba5", "مطبخ"),
    ("talaga", "تلاجة"),
    ("ghassala", "غسالة"),
    ("mahatta", "محطة"),
    ("tazkara", "تذكرة"),
    ("fostan", "فستان"),
])
def test_arabizi_lexicon_batch_33(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected


@pytest.mark.parametrize("arabizi,expected", [
    ("bab", "باب"),
    ("dolab", "دولاب"),
    ("tefl", "طفل"),
    ("wezara", "وزارة"),
    ("mohandis", "مهندس"),
    ("kwayyes", "كويس"),
])
def test_arabizi_lexicon_batch_35(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected


@pytest.mark.parametrize("arabizi,expected", [
    ("mosta2bal", "مستقبل"),
    ("3asr", "عصر"),
    ("agaza", "أجازة"),
    ("tarbiya", "تربية"),
    ("moshkela", "مشكلة"),
    ("marakiz", "مراكز"),
])
def test_arabizi_lexicon_batch_36_time_and_study_words(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected


@pytest.mark.parametrize("arabizi,expected", [
    ("mesafer", "مسافر"),
    ("3asfour", "عصفور"),
    ("shaghal", "شغال"),
    ("bahr", "بحر"),
    ("rageel", "راجل"),
    ("shater", "شاطر"),
])
def test_arabizi_lexicon_batch_28(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected


@pytest.mark.parametrize("arabizi,expected", [
    ("da2i2a", "دقيقة"),
    ("7adsa", "حادثة"),
    ("7ezam", "حزام"),
    ("talamza", "تلامذة"),
    ("masna3", "مصنع"),
    ("do2", "ذوق"),
])
def test_arabizi_lexicon_batch_37(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected


@pytest.mark.parametrize("src,exp", [
    ("sayyara", "سيارة"),
    ("shebak", "شباك"),
    ("korsy", "كرسي"),
    ("trabeza", "ترابيزة"),
    ("shanta", "شنطة"),
    ("2alam", "قلم"),
])
def test_arabizi_lexicon_batch_31(src, exp):
    """Six everyday words whose doubled letters, qaf, or long vowels need lexicon entries (issue #356)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("bortogal", "برتقال"),
    ("matbakh", "مطبخ"),
    ("ma3rad", "معرض"),
    ("saydaliya", "صيدلية"),
    ("taree2", "طريق"),
    ("share3", "شارع"),
])
def test_arabizi_lexicon_batch_34(src, exp):
    """Six everyday place and object words whose 2, 3, or doubled letters need lexicon entries (issue #409)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src, exp", [
    ("2al", "قال"),
    ("2asr", "قصر"),
    ("2albak", "قلبك"),
    ("2adim", "قديم"),
    ("2anon", "قانون"),
    ("2erd", "قرض"),
])
def test_arabizi_qaf_words_in_lexicon_issue_413(src, exp):
    """Six words whose word-initial 2 stands for qaf are covered by lexicon entries (issue #413)."""
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src, exp", [
    ("2akl", "أكل"),
    ("2ams", "أمس"),
    ("2awal", "أول"),
    ("2asl", "أصل"),
    ("2amal", "أمل"),
    ("2amir", "أمير"),
])
def test_arabizi_word_initial_2_is_hamza_on_alef_issue_442(src, exp):
    """A word-initial 2 is hamza on alef, not a bare hamza that cannot start a word (issue #442)."""
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src, exp", [
    ("2alb", "قلب"),       # qaf words stay in the lexicon (issue #413)
    ("wa2t", "وقت"),
    ("2akl 2ams", "أكل أمس"),
    ("el2akl", "الأكل"),   # the article is split off first, so the stem still starts a word
])
def test_arabizi_word_initial_2_change_leaves_other_cases_alone_issue_442(src, exp):
    assert arabizi_to_arabic(src) == exp

@pytest.mark.parametrize("src, exp", [
    ("demagh", "دماغ"),
    ("senan", "سنان"),
    ("ra2aba", "رقبة"),
    ("batn", "بطن"),
    ("tabeeb", "طبيب"),
    ("7omma", "حمى"),
])
def test_arabizi_lexicon_batch_41(src, exp):
    """Six body and health words that the letter rules spell wrongly need lexicon entries (issue #435)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("arabizi,expected", [
    ("feteer", "فطير"),
    ("ta3meya", "طعمية"),
    ("fetar", "فطار"),
    ("3asha", "عشا"),
    ("ghada", "غدا"),
    ("5obz", "خبز"),
])
def test_arabizi_lexicon_batch_38(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected

def test_unseen_features_use_class_priors():
    clf = DialectClassifier().fit({
        "EGY": ["ازيك يا باشا"],
        "GLF": ["شلونك يا طويل العمر"],
    })
    assert clf.scores("xyz") == pytest.approx(clf.priors)
    probabilities = clf.predict_proba("xyz")
    assert probabilities["EGY"] == pytest.approx(0.5)
    assert probabilities["GLF"] == pytest.approx(0.5)


def test_lexicon_entries_are_well_formed():
    """Every LEXICON entry must have a lowercase ASCII key and an Arabic-only trimmed value."""
    from shamy_arabic.arabizi import LEXICON

    for key, value in LEXICON.items():
        assert key == key.strip() and re.fullmatch(r"[a-z0-9' ]+", key), (
            f"LEXICON key {key!r} must be lowercase ASCII ([a-z0-9' ]+)"
        )
        assert value == value.strip(), (
            f"LEXICON value for {key!r} has leading or trailing whitespace: {value!r}"
        )
        assert re.search(r"[\u0600-\u06FF]", value), (
            f"LEXICON value for {key!r} must contain Arabic letters: {value!r}"
        )
        assert not re.search(r"[A-Za-z]", value), (
            f"LEXICON value for {key!r} must not contain Latin letters: {value!r}"
        )


@pytest.mark.parametrize("arabizi, expected", [
    ("jama3a", "جامعة"),
    ("talib", "طالب"),
    ("emte7an", "امتحان"),
    ("shughl", "شغل"),
    ("muwazzaf", "موظف"),
    ("rayes", "رئيس"),
])
def test_arabizi_lexicon_batch_40(arabizi, expected):
    assert arabizi_to_arabic(arabizi) == expected

@pytest.mark.parametrize("src, exp", [
    ("doktor", "دكتور"),
    ("telefon", "تليفون"),
    ("mobile", "موبايل"),
    ("modeer", "مدير"),
    ("7esab", "حساب"),
    ("embare7", "امبارح"),
])
def test_arabizi_lexicon_batch_43(src, exp):
    """Six everyday words the letter rules spell wrongly need lexicon entries (issue #454)."""
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("geneh", "جنيه"),
    ("5asm", "خصم"),
    ("mizan", "ميزان"),
    ("bae3", "بائع"),
    ("tagara", "تجارة"),
    ("fatora", "فاتورة"),
])
def test_arabizi_lexicon_batch_42(src, exp):
    """Money and shopping words need lexicon entries (issue #462)."""
    assert arabizi_to_arabic(src) == exp


# Issue #298, lexicon batch 12: six everyday Egyptian words whose doubled letters
# and missing vowels the letter rules cannot recover.
@pytest.mark.parametrize("src,exp", [
    ("tarabeza", "ترابيزة"),
    ("shebbak", "شباك"),
    ("salla", "سلة"),
    ("7ammam", "حمام"),
    ("mohandes", "مهندس"),
    ("mostashfa", "مستشفى"),
])
def test_arabizi_lexicon_batch_12(src, exp):
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("1,250", "1,250"),
    ("5,000,000", "5,000,000"),
    ("3,5", "3,5"),
    ("السعر 1,250 جنيه", "السعر 1,250 جنيه"),
])
def test_arabizi_comma_inside_number_is_kept(src, exp):
    assert arabizi_to_arabic(src) == exp


@pytest.mark.parametrize("src,exp", [
    ("hello, world", "هلو، ورلد"),
    ("hello, world?", "هلو، ورلد؟"),
    ("hello, 250", "هلو، 250"),
])
def test_arabizi_comma_outside_number_still_converts(src, exp):
    assert arabizi_to_arabic(src) == exp
