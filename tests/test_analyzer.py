import unittest
from collections import Counter

from app import analyzer

TEXTS = [
    "Кот и кот бегает",
    "Кот любит пёс",
    "Пёс и кот дружат",
]


class AnalyzerFrequencyTests(unittest.TestCase):
    def test_collect_terms_counts_words_and_phrases(self):
        words, phrases = analyzer.collect_terms(TEXTS)

        expected_words = Counter(
            {
                "кот": 4,
                "пёс": 2,
                "бегает": 1,
                "любит": 1,
                "дружат": 1,
            }
        )
        expected_phrases = Counter(
            {
                "кот кот": 1,
                "кот бегает": 1,
                "кот кот бегает": 1,
                "кот любит": 1,
                "любит пёс": 1,
                "кот любит пёс": 1,
                "пёс кот": 1,
                "кот дружат": 1,
                "пёс кот дружат": 1,
            }
        )

        self.assertEqual(words, expected_words)
        self.assertEqual(phrases, expected_phrases)


if __name__ == "__main__":
    unittest.main()
