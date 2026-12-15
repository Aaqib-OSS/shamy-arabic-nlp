import doctest
import random
import sys

import pytest

import shamy_arabic  # noqa: F401  (registers the submodule)
from shamy_arabic.tokenize import (Token, tokenize, split_sentences, split_clitics,
                                   number_value, search_key)

#: ``shamy_arabic.tokenize`` the attribute is the function, so the module is looked up by name.
tokenize_module = sys.modules["shamy_arabic.tokenize"]

LONG_TAIL = [
    "قال: «الكتاب 1,250 جنيه»، الساعة 3:30!",
    "وبعدين قالّي: «الكتاب ده مش بتاعي»، والساعة 3:30 م دفع 1,250 جنيه في 2024!",
    "شوف https://example.com/a?b=1#x و www.test.com",
    "#عربي_جديد #عربي @user_1 @مستخدم_٢",
    "مُحَمَّد محـــمد don't e-mail بالتوفيق inshallah",
    "😀 👨\u200d👩\u200d👧 ❤️ 🇪🇬 ١٢٣ ۱۲۳ 3.14 50%",
    "سطر أول.\nسطر ثانٍ؟ نعم!\n\nفقرة جديدة… تابع",
    "",
    "   ",
    "،؛؟!",
    "\u200b\u200f\u0640",
]


@pytest.mark.parametrize("text", LONG_TAIL)
def test_offsets_index_the_input(text):
    for token in tokenize(text):
        assert text[token.start:token.end] == token.text
        assert token.kind in tokenize_module.TOKEN_KINDS


@pytest.mark.parametrize("text", LONG_TAIL)
def test_tokens_are_ordered_and_cover_every_non_space_character(text):
    tokens = tokenize(text)
    covered = []
    previous_end = -1
    for token in tokens:
        assert token.start >= previous_end, "tokens overlap or run backwards"
        previous_end = token.end
        covered.extend(range(token.start, token.end))
    assert covered == [i for i, char in enumerate(text) if not char.isspace()]


def test_random_text_offsets_hold():
    rng = random.Random(5)
    pool = ("ابتثجحخدذرزسشصضطظعغفقكلمنهويأإآىة،؛؟٪«»\u064b\u0651\u0640"
            "0123456789٠١٢٣٤٥٦٧٨٩abcXYZ .,:!?/\\-_@#😀❤\u200d\n\t\u200b")
    for _ in range(2000):
        text = "".join(rng.choice(pool) for _ in range(rng.randint(0, 30)))
        tokens = tokenize(text)
        covered = []
        for token in tokens:
            assert text[token.start:token.end] == token.text
            covered.extend(range(token.start, token.end))
        assert covered == [i for i, char in enumerate(text) if not char.isspace()], repr(text)


@pytest.mark.parametrize("text,expected", [
    ("الكتاب، والساعة", ["الكتاب", "،", "والساعة"]),
    ("ماذا؟ نعم!", ["ماذا", "؟", "نعم", "!"]),
    ("قال: «لا»", ["قال", ":", "«", "لا", "»"]),
    ("100%", ["100", "%"]),
    ("أ.د. أحمد", ["أ", ".", "د", ".", "أحمد"]),
])
def test_arabic_punctuation_is_not_glued_to_words(text, expected):
    assert [token.text for token in tokenize(text)] == expected


@pytest.mark.parametrize("text,expected", [
    ("3:30", ["3:30"]),
    ("1,250", ["1,250"]),
    ("3.14", ["3.14"]),
    ("١٢٣٤", ["١٢٣٤"]),
    ("۱۲۳", ["۱۲۳"]),
    ("2024", ["2024"]),
    ("1,250 و 3:30", ["1,250", "و", "3:30"]),
])
def test_numbers_stay_whole(text, expected):
    assert [token.text for token in tokenize(text)] == expected


@pytest.mark.parametrize("text,kind", [
    ("https://example.com/a?b=1#x", "url"),
    ("www.test.com", "url"),
    ("#عربي_جديد", "hashtag"),
    ("#عربي", "hashtag"),
    ("@user_1", "mention"),
    ("@مستخدم", "mention"),
    ("😀", "emoji"),
    ("👨\u200d👩\u200d👧", "emoji"),
    ("❤️", "emoji"),
    ("🇪🇬", "emoji"),
])
def test_long_tail_kinds(text, kind):
    tokens = tokenize(f"قبل {text} بعد")
    middle = [token for token in tokens if token.text == text]
    assert len(middle) == 1, [token.text for token in tokens]
    assert middle[0].kind == kind


def test_words_keep_their_marks_and_tatweel():
    tokens = tokenize("مُحَمَّد محـــمد")
    assert [token.text for token in tokens] == ["مُحَمَّد", "محـــمد"]
    assert all(token.kind == "word" for token in tokens)


def test_a_word_may_carry_an_internal_hyphen_or_apostrophe():
    assert [token.text for token in tokenize("e-mail don't")] == ["e-mail", "don't"]


def test_mixed_script_words_are_one_token_each():
    assert [token.text for token in tokenize("بالتوفيق inshallah")] == ["بالتوفيق", "inshallah"]


@pytest.mark.parametrize("text,expected", [
    ("سطر أول. سطر ثانٍ؟ نعم!", ["سطر أول.", "سطر ثانٍ؟", "نعم!"]),
    ("واحد\n\nاثنان", ["واحد", "اثنان"]),
    ("بلا نهاية", ["بلا نهاية"]),
    ("", []),
    ("   ", []),
])
def test_sentences(text, expected):
    sentences = split_sentences(text)
    assert [sentence.text for sentence in sentences] == expected
    for sentence in sentences:
        assert text[sentence.start:sentence.end] == sentence.text


def test_a_full_stop_inside_a_number_does_not_end_a_sentence():
    assert [sentence.text for sentence in split_sentences("السعر 3.14 جنيه. تمام")] == \
        ["السعر 3.14 جنيه.", "تمام"]


@pytest.mark.parametrize("text,expected", [
    ("نعم... لا.", ["نعم...", "لا."]),
    ("ماذا؟! نعم.", ["ماذا؟!", "نعم."]),
    ('قال "مرحبا." ثم خرج.', ['قال "مرحبا."', "ثم خرج."]),
    ("انتظر… ثم ذهب.", ["انتظر…", "ثم ذهب."]),
    ("...", []),
    ("؟!", []),
])
def test_sentence_ender_runs_and_closing_quotes(text, expected):
    sentences = split_sentences(text)
    assert [sentence.text for sentence in sentences] == expected
    for prev, curr in zip(sentences, sentences[1:]):
        assert prev.end <= curr.start
    for sentence in sentences:
        assert text[sentence.start:sentence.end] == sentence.text
        assert sentence.text == sentence.text.strip()


def test_clitics_compose_with_taqsim():
    pytest.importorskip("shamy_taqsim")
    token = tokenize("والكتاب")[0]
    split = split_clitics(token)
    assert split["prefixes"] == ["و", "ال"]
    assert split["stem"] == "كتاب"


def test_number_value_composes_with_arqam():
    pytest.importorskip("shamy_arqam")
    assert number_value(tokenize("1,250")[0]) == 1250
    assert number_value(tokenize("٣٠")[0]) == 30
    assert number_value(tokenize("كتاب")[0]) is None

    # Number-shaped tokens that are not single numeric values
    assert number_value(tokenize("3:30")[0]) is None
    assert number_value(tokenize("12:30:45")[0]) is None
    assert number_value(tokenize("1.5.2")[0]) is None


def test_search_key_composes_with_huruf():
    pytest.importorskip("shamy_huruf")
    assert search_key(tokenize("أحمد")[0]) == "احمد"


def test_non_word_tokens_are_not_split():
    with pytest.raises(ValueError):
        split_clitics(tokenize("1,250")[0])


@pytest.mark.parametrize("func", [tokenize, split_sentences])
def test_type_errors(func):
    with pytest.raises(TypeError):
        func(None)


def test_token_is_frozen():
    token = tokenize("كتاب")[0]
    assert token == Token("كتاب", 0, 4, "word")
    with pytest.raises(Exception):
        token.text = "غيره"


def test_module_doctests():
    results = doctest.testmod(tokenize_module, verbose=False)
    assert results.attempted > 0
    assert results.failed == 0
