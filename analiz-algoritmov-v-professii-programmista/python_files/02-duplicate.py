import time
import tracemalloc
import random
import hashlib
from collections import Counter
from itertools import islice


# ---------------- Варианты решения ----------------

def v1_bruteforce(numbers):
    """Полный перебор пар. O(n^2), O(1)."""
    n = len(numbers)
    for i in range(n):
        for j in range(i + 1, n):
            if numbers[i] == numbers[j]:
                return True
    return False


def v2_set(numbers):
    """set + ранний выход. O(n) время, O(n) память."""
    seen = set()
    for x in numbers:
        if x in seen:
            return True
        seen.add(x)
    return False


def v3_len_set(numbers):
    """len(set) != len. O(n) время, O(n) память, без раннего выхода."""
    return len(set(numbers)) != len(numbers)


def v4_sorted_copy(numbers):
    """Сортировка копии + проверка соседей. O(n log n), O(n)."""
    s = sorted(numbers)
    for i in range(1, len(s)):
        if s[i] == s[i - 1]:
            return True
    return False


def v5_sorted_inplace(numbers):
    """Сортировка на месте + соседи. O(n log n), O(log n) стек."""
    numbers.sort()
    for i in range(1, len(numbers)):
        if numbers[i] == numbers[i - 1]:
            return True
    return False


def v6_sorted_any(numbers):
    """Сортировка + any/zip/islice. O(n log n), O(n)."""
    s = sorted(numbers)
    return any(a == b for a, b in zip(s, islice(s, 1, None)))


def v7_bloom(numbers, m=1 << 20, k=3):
    """Фильтр Блума. O(n*k) время, O(m) фиксированная память.
    Возможны ложноположительные срабатывания."""
    bits = bytearray(m // 8)

    def positions(x):
        h = hashlib.md5(str(x).encode()).digest()
        for i in range(k):
            yield int.from_bytes(h[i * 4:i * 4 + 4], "little") % m

    for x in numbers:
        ps = list(positions(x))
        if all(bits[p >> 3] & (1 << (p & 7)) for p in ps):
            return True
        for p in ps:
            bits[p >> 3] |= 1 << (p & 7)
    return False


def v8_counter(numbers):
    """Counter частот. O(n) время, O(u) память, без раннего выхода."""
    return any(c >= 2 for c in Counter(numbers).values())


# ---------------- Замеры ----------------

def measure(func, data, repeat=3, inplace=False):
    """Возвращает (время_мс, пик_памяти_КБ)."""
    # Время: минимум из repeat прогонов
    best_t = float("inf")
    for _ in range(repeat):
        d = data.copy() if inplace else data
        t0 = time.perf_counter()
        func(d)
        best_t = min(best_t, (time.perf_counter() - t0) * 1000.0)

    # Память: пик через tracemalloc на одном прогоне
    tracemalloc.start()
    d = data.copy() if inplace else data
    func(d)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return best_t, peak / 1024.0  # КБ


def run_benchmarks():
    random.seed(42)
    data_1k = [random.randint(0, 10**9) for _ in range(1_000)]
    data_100k = [random.randint(0, 10**9) for _ in range(100_000)]

    variants = [
        ("1. Перебор пар",          v1_bruteforce,     False, True),   # (имя, fn, inplace, skip_100k)
        ("2. set + ранний выход",   v2_set,            False, False),
        ("3. len(set) != len",      v3_len_set,        False, False),
        ("4. Сортировка копии",     v4_sorted_copy,    False, False),
        ("5. Сортировка на месте",  v5_sorted_inplace, True,  False),
        ("6. Сортировка + any/zip", v6_sorted_any,     False, False),
        ("7. Фильтр Блума",         v7_bloom,          False, False),
        ("8. Counter",              v8_counter,        False, False),
    ]

    header = (
        f"{'Вариант':<28}"
        f"{'n=1 000, мс':>14}"
        f"{'n=100 000, мс':>16}"
        f"{'Память, КБ':>14}"
    )
    print(header)
    print("-" * len(header))

    for name, fn, inplace, skip_100k in variants:
        # n = 1 000
        if fn is v1_bruteforce:
            t1, mem = measure(fn, data_1k, repeat=1, inplace=inplace)
        else:
            t1, _ = measure(fn, data_1k, repeat=3, inplace=inplace)

        # n = 100 000
        if skip_100k:
            t2_str = "— (≈ 8 мин)"
            # память берём с n=1 000, т.к. O(n^2) на 100k не запускаем
            if fn is not v1_bruteforce:
                _, mem = measure(fn, data_100k, repeat=1, inplace=inplace)
        else:
            t2, mem = measure(fn, data_100k, repeat=3, inplace=inplace)
            t2_str = f"{t2:.3f}"

        print(f"{name:<28}{t1:>14.3f}{t2_str:>16}{mem:>14.2f}")

    print("\nПояснения:")
    print("  • Время — минимум из 3 прогонов (вариант 1 — 1 прогон из-за O(n²)).")
    print("  • Память — пик tracemalloc на n = 100 000 (для варианта 1 — на n = 1 000).")
    print("  • Вариант 5 сортирует на месте; в замер времени/памяти передаётся копия,")
    print("    чтобы не портить исходные данные, поэтому память включает копию списка.")
    print("  • Вариант 7 использует фиксированные ~128 КБ независимо от n.")


def main():
    print("=" * 72)
    print("Замеры has_duplicate: время и память для 8 вариантов")
    print("=" * 72)
    run_benchmarks()


if __name__ == "__main__":
    main()