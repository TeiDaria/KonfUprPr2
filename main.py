import argparse
import os
import sys
from urllib.parse import urlparse
import urllib.request
import tarfile
import io


# === Проверки и валидация аргументов (Этап 1) ===
def validate_repo(repo):
    parsed = urlparse(repo)
    if parsed.scheme in ("http", "https", "git"):
        return repo
    if os.path.exists(repo):
        return os.path.abspath(repo)
    raise argparse.ArgumentTypeError(f"Неверный путь или URL репозитория: {repo}")

def validate_mode(mode):
    valid_modes = ["local", "remote", "test"]
    if mode not in valid_modes:
        raise argparse.ArgumentTypeError(f"Неверный режим '{mode}'. Допустимые: {', '.join(valid_modes)}")
    return mode


# === Cбор данных (Этап 2) ===
def download_apk_index(repo_url):
    if not repo_url.endswith('/'):
        repo_url += '/'
    apk_index_url = repo_url + "APKINDEX.tar.gz"

    print(f"Загрузка индекса пакетов из: {apk_index_url}")
    try:
        with urllib.request.urlopen(apk_index_url) as response:
            data = response.read()
        return data
    except Exception as e:
        print(f"Ошибка при загрузке индекса: {e}")
        sys.exit(1)

def parse_dependencies(apk_data, package_name):
    with tarfile.open(fileobj=io.BytesIO(apk_data), mode="r:gz") as tar:
        apk_file = tar.extractfile("APKINDEX")
        content = apk_file.read().decode("utf-8")

    packages = content.split("\n\n")
    for pkg in packages:
        lines = pkg.strip().split("\n")
        name = None
        deps = []
        for line in lines:
            if line.startswith("P:"):
                name = line[2:]
            elif line.startswith("D:"):
                deps = line[2:].split()
        if name == package_name:
            return deps
    return None


# === Основная функция ===
def main():
    parser = argparse.ArgumentParser(description="Инструмент визуализации зависимостей (Этап 2)")
    parser.add_argument("--package-name", required=True, help="Имя анализируемого пакета")
    parser.add_argument("--repo", required=True, type=validate_repo, help="URL или путь к репозиторию")
    parser.add_argument("--mode", required=True, type=validate_mode, help="Режим работы: local | remote | test")
    args = parser.parse_args()

    print("\nКонфигурация запуска:")
    print(f"package-name: {args.package_name}")
    print(f"repo: {args.repo}")
    print(f"mode: {args.mode}")

    # --- Этап 2: извлекаем зависимости ---
    if args.mode == "remote":
        apk_data = download_apk_index(args.repo)
        deps = parse_dependencies(apk_data, args.package_name)

        print("\nРезультат анализа:")
        if deps is None:
            print(f"Пакет '{args.package_name}' не найден в репозитории.")
        elif len(deps) == 0:
            print(f"Пакет '{args.package_name}' не имеет зависимостей.")
        else:
            print(f"Прямые зависимости для '{args.package_name}':")
            for d in deps:
                print(f"  - {d}")
    else:
        print("\nРежим не remote — анализ пропущен (используйте --mode remote).")


if __name__ == "__main__":
    main()
