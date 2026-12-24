"""shamy-arabic-nlp against pyarabic on the same three tasks.

    python -m pip install pyarabic
    python benchmarks/compare.py

Each number is strings per second: the best of five runs over the same 2,000 short
sentences, on the machine you run it on. Higher is better. Compare the tasks, not the
libraries: pyarabic does a lot this library does not, and the two are not interchangeable.
"""

import sys
import time
from importlib.metadata import version

import pyarabic.araby as araby

from shamy_arabic import normalize, strip_diacritics

SENTENCES = [
    "أَهْلاً بِكُم ١٢٣ جداااا؟",
    "اللَّهُ أَكْبَرُ، وَالْحَمْدُ لِلَّهِ",
    "مُحَمَّدٌ عَلِيٌّ إِبْرَاهِيمُ آمنَ",
    "مدرسة الأطفال كبيرة جداً ٢٠٢٤",
    "عَلَى مَبْدَأِ ٱلتَّعَاوُنِ",
] * 400


def rate(func, repeat=5):
    best = float("inf")
    for _ in range(repeat):
        start = time.perf_counter()
        for sentence in SENTENCES:
            func(sentence)
        best = min(best, time.perf_counter() - start)
    return len(SENTENCES) / best


def main():
    tasks = [
        ("strip diacritics", strip_diacritics, araby.strip_tashkeel),
        (
            "unify alef and hamza forms",
            lambda s: normalize(s, diacritics=False, digits=False, punct=False, repeats=0),
            araby.normalize_hamza,
        ),
        (
            "strip diacritics and unify alef",
            normalize,
            lambda s: araby.normalize_hamza(araby.strip_tashkeel(s)),
        ),
    ]
    print("| task | shamy-arabic-nlp | pyarabic | ratio |")
    print("| --- | ---: | ---: | ---: |")
    for name, ours, theirs in tasks:
        a, b = rate(ours), rate(theirs)
        print(f"| {name} | {a:,.0f}/s | {b:,.0f}/s | {a / b:.2f}x |")
    print("\nMeasured against pyarabic %s." % version("pyarabic"))


if __name__ == "__main__":
    sys.exit(main())
