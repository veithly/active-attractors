"""Compare against direct substring enumeration, without suffix algorithms."""

from itertools import product
import random
import unittest

from active_attractors import ActiveIndex


def oracle(word, inactive):
    patterns = {}
    for i in range(len(word)):
        for end in range(i + 1, len(word) + 1):
            text = word[i:end]
            if any(c != inactive for c in text):
                patterns.setdefault(text, []).append(i)
    count = [0] * (len(word) + 1)
    for text in patterns:
        count[len(text)] += 1
    bound = max(((v + i - 1) // i for i, v in enumerate(count) if i), default=0)
    return patterns, bound


def failures(patterns, marks):
    return {text for text, starts in patterns.items()
            if not any(i <= x < i + len(text) for i in starts for x in marks)}


class ActiveTests(unittest.TestCase):
    def compare(self, word, inactive, mark_sets):
        patterns, bound = oracle(word, inactive)
        index = ActiveIndex(word, inactive)
        self.assertEqual(index.lower_bound(), bound)
        plain, reduced = index.construct(), index.construct(trim=True)
        self.assertLessEqual(reduced, plain)
        self.assertTrue(all(word[x] != inactive for x in plain))
        self.assertFalse(failures(patterns, plain))
        self.assertFalse(failures(patterns, reduced))
        for x in reduced:
            self.assertTrue(failures(patterns, reduced - {x}))
        for marks in mark_sets:
            missed = failures(patterns, marks)
            witness = index.witness(marks)
            self.assertEqual(witness is None, not missed, (word, marks))
            if witness is not None:
                text = word[witness.start:witness.stop]
                self.assertIn(text, missed)
                self.assertEqual(witness.occurrences, len(patterns[text]))

    def test_all_ternary_words_and_legal_mark_sets(self):
        for n in range(7):
            for chars in product(".ab", repeat=n):
                word = "".join(chars)
                active = [i for i, c in enumerate(word) if c != "."]
                self.compare(word, ".", ({x for x, b in zip(active, bits) if b}
                                         for bits in product((0, 1), repeat=len(active))))

    def test_unicode(self):
        rng = random.Random(723)
        for _ in range(120):
            word = "".join(rng.choices("🐦...家🚲", k=rng.randrange(1, 26)))
            self.compare(word, ".", [{i for i, c in enumerate(word)
                                      if c != "." and rng.randrange(2)} for _ in range(8)])

    def test_long_prefixes(self):
        index = ActiveIndex("1" * 12000)
        self.assertEqual(index.lower_bound(), 1)
        self.assertIsNone(index.witness([11999]))
        self.assertIsNone(index.witness([0]))
        self.assertIsNotNone(index.witness([]))

    def test_inactive(self):
        for word in ("", "00000"):
            index = ActiveIndex(word)
            self.assertEqual(index.lower_bound(), 0)
            self.assertEqual(index.construct(), frozenset())
            self.assertIsNone(index.witness([]))

    def test_ineligible(self):
        index = ActiveIndex("011")
        for i in (-1, 0, 3, True, 1.0, "1", None):
            with self.assertRaises(ValueError):
                index.witness([i])
        for inactive in ("", "00", None):
            with self.assertRaises(ValueError):
                ActiveIndex("01", inactive)
        with self.assertRaises(TypeError):
            ActiveIndex([0, 1])

    def test_duplicate_marks(self):
        index = ActiveIndex("0110011")
        self.assertEqual(index.witness([1]), index.witness([1, 1]))


if __name__ == "__main__":
    unittest.main()
