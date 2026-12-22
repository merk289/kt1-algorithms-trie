import argparse
from pathlib import Path

from search_engine import RequestManager, Trie


def process_queue(manager: RequestManager) -> None:
    while manager.queue:
        request, result = manager.process_next()
        if request.delete:
            action = "удаление"
            result = "удалено" if result else "слово не найдено"
        else:
            action = "префикс"
        print(f"Приоритет {request.priority}, {action} {request.text!r} -> {result}")


def interactive(manager: RequestManager) -> None:
    print("Поиск — 0 b или 1 app. Удаление — 1 delete book.")
    print("0 — обычный запрос, 1 — VIP. Для общей пятёрки введите только приоритет.")
    print("Пустая строка запускает обработку очереди. exit завершает работу.")
    while True:
        try:
            line = input("> ").strip()
        except EOFError:
            line = "exit"
        if not line or line.casefold() == "exit":
            process_queue(manager)
            if line:
                return
            continue

        parts = line.split()
        if parts[0] not in ("0", "1") or len(parts) > 3:
            print("Введите 0 или 1, затем префикс или команду delete и слово.")
            continue
        priority = int(parts[0])
        if len(parts) == 3:
            if parts[1].casefold() != "delete":
                print("Для удаления введите, например, 1 delete book.")
                continue
            manager.submit(parts[2], priority, delete=True)
        else:
            manager.submit(parts[1] if len(parts) == 2 else "", priority)


def main() -> None:
    parser = argparse.ArgumentParser(description="Автодополнение по частоте слов")
    parser.add_argument("--file", type=Path, default=Path(__file__).with_name("words.txt"),
                        help="текстовый файл словаря в UTF-8")
    parser.add_argument("--heap", choices=["min", "max"], default="min",
                        help="тип кучи для ранжирования")
    parser.add_argument("-i", "--interactive", action="store_true",
                        help="принимать запросы с клавиатуры")
    args = parser.parse_args()

    trie = Trie(args.heap)
    try:
        trie.load_file(args.file)
    except (OSError, UnicodeError) as error:
        parser.error(f"Не удалось прочитать словарь {args.file} — {error}")
    manager = RequestManager(trie)
    if args.interactive:
        interactive(manager)
    else:
        manager.submit("b", 0)
        manager.submit("app", 1)
        process_queue(manager)


if __name__ == "__main__":
    main()
