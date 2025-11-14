import argparse
import os
import sys
from urllib.parse import urlparse
import urllib.request
import tarfile
import io

# -------------------------- этап 1 - валидация -----------------------------

def validate_repo(repo):
    parsed = urlparse(repo)
    if parsed.scheme in ("http", "https"):
        return repo
    if os.path.exists(repo):
        return os.path.abspath(repo)
    raise argparse.ArgumentTypeError(f"Неверный путь или URL репозитория: {repo}")


def validate_mode(mode):
    valid = ["local", "remote", "test"]
    if mode not in valid:
        raise argparse.ArgumentTypeError(f"Неверный режим '{mode}'. Используйте: {', '.join(valid)}")
    return mode

# -------------------------- этап 2 - загрузка данных -----------------------------

def download_apk_index(repo_url):
    if not repo_url.endswith('/'):
        repo_url += '/'

    apk_index_url = repo_url + "APKINDEX.tar.gz"
    print(f"Загрузка индекса пакетов из: {apk_index_url}")

    try:
        with urllib.request.urlopen(apk_index_url) as response:
            return response.read()
    except Exception as e:
        print(f"Ошибка загрузки: {e}")
        sys.exit(1)


def parse_dependencies(apk_data, package_name):
    """Парсинг APKINDEX и получение прямых зависимостей пакета."""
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


def load_test_graph(path):
    """Чтение заранее подготовленного текстового графа."""
    graph = {}

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            if ":" not in line:
                continue
            name, deps_str = line.split(":")
            deps = deps_str.strip().split() if deps_str.strip() else []
            graph[name.strip()] = deps

    return graph

# -------------------------- этап 3 - построение графа и dfs -----------------------------

def build_dependency_graph(start_pkg, get_deps_func):
    """
    Строит граф зависимостей, выполняя DFS без рекурсии.
    Возвращает полный граф в виде словаря.
    """
    graph = {}
    visited = set()
    stack = [start_pkg]

    while stack:
        pkg = stack.pop()

        if pkg in visited:
            continue

        deps = get_deps_func(pkg)
        deps = deps if deps is not None else []

        graph[pkg] = deps
        visited.add(pkg)

        for d in deps:
            if d not in visited:
                stack.append(d)

    return graph


def find_cycles(graph):
    """
    Поиск циклов в уже построенном графе.
    Используется рекурсивный DFS-стек (безопасно, т.к. граф уже ограничен).
    Возвращает список списков — каждый список это цикл.
    """
    visited = set()
    stack = []
    cycles = []

    def dfs(node):
        visited.add(node)
        stack.append(node)

        for dep in graph.get(node, []):
            if dep not in visited:
                dfs(dep)
            elif dep in stack:
                cycle_start = stack.index(dep)
                cycles.append(stack[cycle_start:].copy())

        stack.pop()

    for node in graph:
        if node not in visited:
            dfs(node)

    return cycles


# -------------------------- вывод -----------------------------

def print_graph(graph):
    print("\nПолный граф зависимостей:")
    for pkg, deps in graph.items():
        if deps:
            print(f"  {pkg} → {', '.join(deps)}")
        else:
            print(f"  {pkg} → (нет зависимостей)")


def print_transitive(graph, start):
    visited = set()
    stack = list(graph.get(start, []))

    while stack:
        x = stack.pop()
        if x not in visited:
            visited.add(x)
            stack.extend(graph.get(x, []))

    print(f"\nПолный список транзитивных зависимостей {start}:")
    if visited:
        print(" ", ", ".join(sorted(visited)))
    else:
        print("  (нет)")


def print_cycles(cycles):
    print("\nОбнаруженные циклы:")
    if not cycles:
        print("  Циклов нет.")
        return
    for cycle in cycles:
        print("  " + " → ".join(cycle) + f" → {cycle[0]} (цикл)")


# --------------------------main -----------------------------
def main():
    parser = argparse.ArgumentParser(description="Инструмент визуализации зависимостей")
    parser.add_argument("--package-name", required=True)
    parser.add_argument("--repo", required=True, type=validate_repo)
    parser.add_argument("--mode", required=True, type=validate_mode)
    args = parser.parse_args()

    print("\nКонфигурация запуска:")
    print(f"package-name: {args.package_name}")
    print(f"repo: {args.repo}")
    print(f"mode: {args.mode}")

    # -------- TEST MODE --------
    if args.mode == "test":
        print("\nРежим TEST: загрузка тестового графа...")
        test_graph = load_test_graph(args.repo)

        get_deps = lambda pkg: test_graph.get(pkg, [])

        graph = build_dependency_graph(args.package_name, get_deps)
        cycles = find_cycles(graph)

        print_graph(graph)
        print_transitive(graph, args.package_name)
        print_cycles(cycles)
        return

    # -------- REMOTE MODE --------
    if args.mode == "remote":
        apk_data = download_apk_index(args.repo)
        get_deps = lambda pkg: parse_dependencies(apk_data, pkg)

        graph = build_dependency_graph(args.package_name, get_deps)
        cycles = find_cycles(graph)

        print_graph(graph)
        print_transitive(graph, args.package_name)
        print_cycles(cycles)
        return

    print("\nРежим 'local' не реализован.")


if __name__ == "__main__":
    main()

