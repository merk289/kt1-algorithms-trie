import unittest
from collections import Counter
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from search_engine import PriorityQueue, RequestManager, Trie


class TrieTests(unittest.TestCase):
    def test_example(self):
        for mode in ("min", "max"):
            with self.subTest(mode=mode):
                trie = Trie(mode)
                trie.load_file(Path(__file__).with_name("words.txt"))
                self.assertEqual(trie.autocomplete("app"), ["apple", "application"])
                self.assertEqual(trie.autocomplete("b"), ["book", "bee", "bat", "banana", "ball"])
                self.assertEqual(trie.autocomplete("xyz"), [])
                self.assertTrue(trie.delete("book"))
                self.assertEqual(trie.autocomplete("b"), ["bee", "bat", "banana", "ball", "binary"])

    def test_file_and_case(self):
        trie = Trie()
        with TemporaryDirectory() as folder:
            path = Path(folder) / "text.txt"
            path.write_text("Кот, кот! КОТёнок.\nЁж ёж, 100.", encoding="utf-8-sig")
            trie.load_file(path)
        self.assertTrue(trie.search("КОТ"))
        self.assertFalse(trie.search("ко"))
        self.assertEqual(trie.autocomplete("Ко"), ["кот", "котёнок"])
        self.assertEqual(trie.autocomplete(""), ["кот", "ёж", "котёнок"])

    def test_ties_and_frequency_update(self):
        trie = Trie()
        for word in ["az", "af", "ae", "ad", "ac", "ab", "aa"]:
            trie.insert(word)
        self.assertEqual(trie.autocomplete("a"), ["aa", "ab", "ac", "ad", "ae"])
        trie.insert("az")
        self.assertEqual(trie.autocomplete("a"), ["az", "aa", "ab", "ac", "ad"])
        self.assertEqual(trie.root.children["a"].children["z"].frequency, 2)

    def test_delete_prefix_and_prune_branch(self):
        trie = Trie()
        for word in ["car", "car", "cart"]:
            trie.insert(word)
        self.assertFalse(trie.delete("ca"))
        self.assertTrue(trie.delete("car"))
        self.assertFalse(trie.search("car"))
        self.assertFalse(trie.delete("car"))
        self.assertEqual(trie.autocomplete("car"), ["cart"])
        self.assertTrue(trie.delete("cart"))
        self.assertEqual(trie.root.children, {})
        self.assertEqual(trie.autocomplete(""), [])

    def test_mixed_operations_against_full_sort(self):
        rng = Random(42)
        tries = [Trie("min"), Trie("max")]
        counts = Counter()
        for _ in range(500):
            word = "".join(rng.choices("abc", k=rng.randint(1, 5)))
            if rng.random() < 0.3:
                for trie in tries:
                    self.assertEqual(trie.delete(word), word in counts)
                counts.pop(word, None)
            else:
                counts[word] += 1
                for trie in tries:
                    trie.insert(word)
            prefix = word[:rng.randint(0, len(word))]
            matches = [w for w in counts if w.startswith(prefix)]
            expected = sorted(matches, key=lambda w: (-counts[w], w))[:5]
            for trie in tries:
                self.assertEqual(trie.autocomplete(prefix), expected)


class QueueTests(unittest.TestCase):
    def test_priority_and_fifo(self):
        queue = PriorityQueue()
        queue.enqueue("b", 0)
        queue.enqueue("z", 1)
        queue.enqueue("a", 1)
        queue.enqueue("c", 0)
        self.assertEqual([queue.dequeue() for _ in range(4)], ["z", "a", "b", "c"])
        with self.assertRaises(IndexError):
            queue.dequeue()

    def test_delete_in_queue(self):
        trie = Trie()
        trie.insert("book")
        manager = RequestManager(trie)
        manager.submit("b", 0)
        manager.submit("b", 1)
        manager.submit("book", 1, delete=True)
        self.assertEqual(manager.process_next()[1], ["book"])
        self.assertIs(manager.process_next()[1], True)
        self.assertEqual(manager.process_next()[1], [])
        self.assertFalse(manager.queue)


if __name__ == "__main__":
    unittest.main()
