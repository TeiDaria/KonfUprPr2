import argparse
import os
import sys
from urllib.parse import urlparse

def validate_repo(repo):
    """Проверка, является ли параметр корректным путем или URL."""
    # Проверяем, URL ли это
    parsed = urlparse(repo)
    if parsed.scheme in ("http", "https", "git"):
        return repo
    # Проверяем локальный путь
    if os.path.exists(repo):
        return os.path.abspath(repo)
    raise argparse.ArgumentTypeError(f"Неверный путь или URL репозитория: {repo}")

def validate_mode(mode):
    """Проверка режима работы."""
    valid_modes = ["local", "remote", "test"]
    if mode not in valid_modes:
        raise argparse.ArgumentTypeError(f"Неверный режим '{mode}'. Допустимые: {', '.join(valid_modes)}")
    return mode

def main():
    parser = argparse.ArgumentParser(
        description="Инструмент визуализации графа зависимостей (Этап 1)"
    )

    parser.add_argument(
        "--package-name",
        required=True,
        help="Имя анализируемого пакета",
    )

    parser.add_argument(
        "--repo",
        required=True,
        type=validate_repo,
        help="Путь или URL тестового репозитория",
    )

    parser.add_argument(
        "--mode",
        required=True,
        type=validate_mode,
        help="Режим работы с тестовым репозиторием: local | remote | test",
    )

    # Парсим аргументы
    try:
        args = parser.parse_args()
    except SystemExit as e:
        print("Ошибка: неверные параметры запуска.\n", file=sys.stderr)
        sys.exit(1)

    # Вывод параметров в формате ключ-значение
    print("Конфигурация запуска:")
    print(f"package-name: {args.package_name}")
    print(f"repo: {args.repo}")
    print(f"mode: {args.mode}")

if __name__ == "__main__":
    main()

