from pathlib import Path
from random import Random
from statistics import median
from time import perf_counter

from search_engine import RequestManager, Trie


def run(trie: Trie, queries: list[tuple[str, int]]) -> tuple[float, float]:
    manager = RequestManager(trie)
    start = perf_counter()
    for prefix, priority in queries:
        manager.submit(prefix, priority)
    queued = perf_counter()
    while manager.queue:
        manager.process_next()
    end = perf_counter()
    return end - queued, end - start


def main() -> None:
    rng = Random(42)
    prefixes = ["a", "app", "appl", "apple", "b", "ba", "be", "bi", "bo", "z"]
    queries = [(rng.choice(prefixes), i % 2) for i in range(10_000)]
    rng.shuffle(queries)
    print("10 000 запросов, из них 5 000 VIP. Медиана 7 запусков.")
    for mode in ("min", "max"):
        trie = Trie(mode)
        trie.load_file(Path(__file__).with_name("words.txt"))
        run(trie, queries)
        samples = [run(trie, queries) for _ in range(7)]
        processing = median(t for t, _ in samples)
        total = median(t for _, t in samples)
        rate = f"{len(queries) / total:,.0f}".replace(",", " ")
        print(f"{mode}-heap — обработка {processing * 1000:.2f} мс, "
              f"с постановкой в очередь {total * 1000:.2f} мс "
              f"({rate} запросов/с)")


if __name__ == "__main__":
    main()
