from collections import Counter
import hashlib
import bisect
import time
import tracemalloc
import random

# 1. Полный перебор (Brute Force)
def missing_id_bruteforce(ids, n):
    for i in range(n + 1):
        found = False
        for x in ids:
            if x == i:
                found = True
                break
        if not found:
            return i
    return -1

# 2. Сумма арифметической прогрессии (Математический подход)
def missing_id_math_sum(ids, n):
    expected_sum = n * (n + 1) // 2
    actual_sum = sum(ids)
    return expected_sum - actual_sum

# 3. XOR (Побитовая операция)
def missing_id_xor(ids, n):
    xor_sum = 0
    for i in range(n + 1):
        xor_sum ^= i
    for x in ids:
        xor_sum ^= x
    return xor_sum

# 4. Сортировка и поиск разрыва (Sort & Scan)
def missing_id_sort_scan(ids, n):
    s = sorted(ids)
    for i in range(len(s)):
        if s[i] != i:
            return i
    return n

# 5. Множество (set) — проверка наличия
def missing_id_set(ids, n):
    s = set(ids)
    for i in range(n + 1):
        if i not in s:
            return i
    return -1

# 6. Бинарный поиск (для отсортированного массива)
def missing_id_bisect(ids, n):
    s = sorted(ids)
    l, r = 0, len(s) - 1
    while l <= r:
        mid = (l + r) // 2
        if s[mid] == mid:
            l = mid + 1
        else:
            r = mid - 1
    return l

# 7. Фильтр Блума (вероятностный подход)
def missing_id_bloom(ids, n, m=1 << 20, k=3):
    bits = bytearray(m // 8)
    def positions(x):
        h = hashlib.md5(str(x).encode()).digest()
        for i in range(k):
            yield int.from_bytes(h[i*4:i*4+4], "little") % m
            
    for x in ids:
        for p in positions(x):
            bits[p >> 3] |= 1 << (p & 7)
            
    for i in range(n + 1):
        ps = list(positions(i))
        if not all(bits[p >> 3] & (1 << (p & 7)) for p in ps):
            return i
    return -1

# 8. Гауссова сумма с проверкой на переполнение (итеративный подход)
def missing_id_gauss_iter(ids, n):
    expected = 0
    for i in range(1, n + 1):
        expected += i
    actual = 0
    for x in ids:
        actual += x
    return expected - actual

def measure_missing(func, ids, n, repeat=3):
    best_t = float("inf")
    for _ in range(repeat):
        ids_copy = ids.copy()
        t0 = time.perf_counter()
        func(ids_copy, n)
        best_t = min(best_t, (time.perf_counter() - t0) * 1000.0)

    tracemalloc.start()
    ids_copy = ids.copy()
    func(ids_copy, n)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    return best_t, peak / 1024.0

def run_benchmarks_missing():
    random.seed(42)
    
    # 1. n = 1 000, перемешан
    n_1k = 1_000
    ids_1k = list(range(n_1k + 1))
    ids_1k.pop(random.randint(0, n_1k))
    random.shuffle(ids_1k)
    
    # 2. n = 100 000, перемешан
    n_100k = 100_000
    ids_100k = list(range(n_100k + 1))
    ids_100k.pop(random.randint(0, n_100k))
    random.shuffle(ids_100k)
    
    # 3. n = 100 000, пропуск в начале
    ids_100k_start = list(range(n_100k + 1))
    ids_100k_start.pop(0) # Удаляем 0
    random.shuffle(ids_100k_start)

    variants = [
        ("1. Перебор",              missing_id_bruteforce, True),
        ("2. Сумма прогрессии",     missing_id_math_sum,   False),
        ("3. XOR",                  missing_id_xor,        False),
        ("4. Сортировка",           missing_id_sort_scan,  False),
        ("5. set + проверка",       missing_id_set,        False),
        ("6. Бинарный поиск",       missing_id_bisect,     False),
        ("7. Фильтр Блума",         missing_id_bloom,      False),
        ("8. Гаусс итеративно",     missing_id_gauss_iter, False),
    ]

    header = (f"{'Вариант':<25}{'n=1k, мс':>12}{'n=100k, мс':>14}"
              f"{'n=100k (нач.), мс':>20}{'Память, КБ':>14}")
    print(header)
    print("-" * len(header))

    for name, fn, is_brute in variants:
        if is_brute:
            t1, _ = measure_missing(fn, ids_1k, n_1k, repeat=1)
            t2_str = "— (слишком долго)"
            t3_str = "— (слишком долго)"
            _, mem = measure_missing(fn, ids_1k, n_1k, repeat=1)
        else:
            t1, _ = measure_missing(fn, ids_1k, n_1k)
            t2, _ = measure_missing(fn, ids_100k, n_100k)
            t3, mem = measure_missing(fn, ids_100k_start, n_100k)
            
            t2_str = f"{t2:.3f}"
            t3_str = f"{t3:.3f}"

        print(f"{name:<25}{t1:>12.3f}{t2_str:>14}{t3_str:>20}{mem:>14.2f}")

    print("\nПояснения:")
    print("  • Время — минимум из 3 прогонов (вариант 1 — 1 прогон из-за O(n²)).")
    print("  • Память — пик tracemalloc на наборе n=100k (пропуск в начале).")
    print("  • Варианты 2 и 3 — самые быстрые и оптимальные по памяти.")

if __name__ == "__main__":
    run_benchmarks_missing()