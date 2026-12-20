import subprocess
import sys

import pytest

from arabic_light_stemmer import is_stopword, light_normalize, stem, stem_text


@pytest.mark.parametrize(
    "word,expected",
    [
        ("والكتاب", "كتاب"),
        ("بالبيت", "بيت"),
        ("المدارس", "مدارس"),
        ("الطلاب", "طلاب"),
        ("المدرسة", "مدرس"),
        ("معلمون", "معلم"),
        ("معلمات", "معلم"),
        ("مهندسين", "مهندس"),
        ("كتابها", "كتاب"),
        ("مكتبات", "مكتب"),
        ("كتاب", "كتاب"),
        ("سيارة", "سيار"),
        ("لها", "لها"),
        ("ال", "ال"),
    ],
)
def test_known_stems(word, expected):
    assert stem(word) == expected


def test_short_words_are_left_alone():
    for w in ["بيت", "هو", "ما", "لا"]:
        assert stem(w) == w


def test_one_letter_prefix_needs_a_long_word():
    # documented limitation: 4-letter words keep their first letter
    assert stem("وبيت") == "وبيت"
    assert stem("وبيوتها") == "بيوت"


def test_diacritics_and_tatweel_are_removed():
    assert stem("المُعَلِّمِين") == "معلم"
    assert stem("كـــتاب") == "كتاب"


def test_alef_and_ya_folding():
    assert light_normalize("مصطفى") == "مصطفي"
    assert light_normalize("أحمد") == "احمد"


def test_stem_text_and_stopwords():
    stems = stem_text("الطلاب في المدارس")
    assert stems == ["طلاب", "في", "مدارس"]
    assert stem_text("الطلاب في المدارس", drop_stopwords=True) == ["طلاب", "مدارس"]


def test_is_stopword():
    assert is_stopword("في")
    assert is_stopword("الَّذِي")      # after normalisation
    assert not is_stopword("المدرسة")


def test_stemming_is_stable():
    for w in ["المدارس", "والكتاب", "مهندسين", "مكتبات"]:
        assert stem(stem(w)) == stem(w)


def test_cli_words():
    out = subprocess.run([sys.executable, "-m", "arabic_light_stemmer", "المدارس", "كتابها"],
                         capture_output=True, text=True, check=True)
    assert out.stdout.split("\n")[0] == "المدارس\tمدارس"


def test_cli_json():
    out = subprocess.run([sys.executable, "-m", "arabic_light_stemmer", "--text", "الطلاب في المدارس", "--json"],
                         capture_output=True, text=True, check=True)
    assert '["طلاب", "في", "مدارس"]' in out.stdout
