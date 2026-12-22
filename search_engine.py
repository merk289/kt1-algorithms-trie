import heapq
import re
from dataclasses import dataclass, field
from itertools import count
from pathlib import Path


TOP_SIZE = 5
WORD = re.compile(r"[^\W\d_]+(?:[-'’][^\W\d_]+)*")


@dataclass(frozen=True, slots=True)
class Entry:
    word: str
    frequency: int

    def __lt__(self, other: "Entry") -> bool:
        if self.frequency == other.frequency:
            return self.word > other.word
        return self.frequency < other.frequency


@dataclass(slots=True)
class TrieNode:
    children: dict[str, "TrieNode"] = field(default_factory=dict)
    is_end: bool = False
    frequency: int = 0
    top: list[Entry] = field(default_factory=list)


class Trie:
    def __init__(self, heap_mode: str = "min"):
        if heap_mode not in ("min", "max"):
            raise ValueError("Допустимые режимы кучи — min и max")
        self.heap_mode = heap_mode
        self.root = TrieNode()

    def _select_top(self, candidates: list[Entry]) -> list[Entry]:
        if self.heap_mode == "max":
            heapq.heapify_max(candidates)
            if len(candidates) <= TOP_SIZE:
                return candidates
            return [heapq.heappop_max(candidates) for _ in range(TOP_SIZE)]

        top = []
        for entry in candidates:
            if len(top) < TOP_SIZE:
                heapq.heappush(top, entry)
            elif top[0] < entry:
                heapq.heapreplace(top, entry)
        return top

    def insert(self, word: str) -> None:
        word = word.strip().casefold()
        if not word:
            return
        node = self.root
        path = [node]
        for char in word:
            if char not in node.children:
                node.children[char] = TrieNode()
            node = node.children[char]
            path.append(node)
        node.is_end = True
        node.frequency += 1
        updated = Entry(word, node.frequency)

        for parent in path:
            candidates = [e for e in parent.top if e.word != word]
            candidates.append(updated)
            parent.top = self._select_top(candidates)

    def load_file(self, path: str | Path) -> None:
        with open(path, encoding="utf-8-sig") as source:
            for line in source:
                for word in WORD.findall(line):
                    self.insert(word)

    def _find(self, text: str) -> TrieNode | None:
        node = self.root
        for char in text.strip().casefold():
            node = node.children.get(char)
            if node is None:
                return None
        return node

    def search(self, word: str) -> bool:
        node = self._find(word)
        return node is not None and node.is_end

    def autocomplete(self, prefix: str) -> list[str]:
        node = self._find(prefix)
        if node is None:
            return []
        heap = node.top.copy()
        if self.heap_mode == "max":
            return [heapq.heappop_max(heap).word for _ in range(len(heap))]
        words = [heapq.heappop(heap).word for _ in range(len(heap))]
        words.reverse()
        return words

    def delete(self, word: str) -> bool:
        word = word.strip().casefold()
        path = [self.root]
        for char in word:
            child = path[-1].children.get(char)
            if child is None:
                return False
            path.append(child)
        if not path[-1].is_end:
            return False
        path[-1].is_end = False
        path[-1].frequency = 0

        for depth in range(len(word), -1, -1):
            node = path[depth]
            if depth and not node.is_end and not node.children:
                del path[depth - 1].children[word[depth - 1]]
                continue
            candidates = [entry for child in node.children.values() for entry in child.top]
            if node.is_end:
                candidates.append(Entry(word[:depth], node.frequency))
            node.top = self._select_top(candidates)
        return True


class PriorityQueue:
    def __init__(self):
        self._heap = []
        self._order = count()

    def enqueue(self, request, priority: int) -> None:
        heapq.heappush(self._heap, (-priority, next(self._order), request))

    def dequeue(self):
        if not self._heap:
            raise IndexError("Очередь пуста")
        return heapq.heappop(self._heap)[2]

    def __len__(self) -> int:
        return len(self._heap)


@dataclass(frozen=True, slots=True)
class Request:
    text: str
    priority: int
    delete: bool = False


class RequestManager:
    def __init__(self, trie: Trie):
        self.trie = trie
        self.queue = PriorityQueue()

    def submit(self, text: str, priority: int, *, delete: bool = False) -> None:
        self.queue.enqueue(Request(text, priority, delete), priority)

    def process_next(self) -> tuple[Request, list[str] | bool]:
        request = self.queue.dequeue()
        if request.delete:
            return request, self.trie.delete(request.text)
        return request, self.trie.autocomplete(request.text)
