from collections import Counter
from itertools import groupby
import bisect
import hashlib
import time
import tracemalloc
import random

# 1. Полный перебор пар (Brute Force)
def common_unique_bruteforce(left, right):
    res = []
    for x in left:
        if x not in res:
            for y in right:
                if x == y:
                    res.append(x)
                    break
    return res

# 2. Множества (set intersection) — классический подход
def common_unique_set(left, right):
    return list(set(left) & set(right))

# 3. Сортировка + два указателя (Two Pointers)
def common_unique_two_pointers(left, right):
    s_left = sorted(set(left))
    s_right = sorted(set(right))
    res = []
    i = j = 0
    while i < len(s_left) and j < len(s_right):
        if s_left[i] == s_right[j]:
            res.append(s_left[i])
            i += 1
            j += 1
        elif s_left[i] < s_right[j]:
            i += 1
        else:
            j += 1
    return res

# 4. Хеш-таблица частот (Counter)
def common_unique_counter(left, right):
    c_left = Counter(left)
    c_right = Counter(right)
    return [x for x in c_left if x in c_right]

# 5. Фильтр Блума (вероятностный, малая память)
def common_unique_bloom(left, right, m=1 << 20, k=3):
    bits = bytearray(m // 8)
    def positions(x):
        h = hashlib.md5(str(x).encode()).digest()
        for i in range(k):
            yield int.from_bytes(h[i*4:i*4+4], "little") % m
            
    # Заполняем фильтр левым списком
    for x in left:
        for p in positions(x):
            bits[p >> 3] |= 1 << (p & 7)
            
    res = set()
    for y in right:
        ps = list(positions(y))
        if all(bits[p >> 3] & (1 << (p & 7)) for p in ps):
            res.add(y)
    return list(res)

# 6. Бинарный поиск (Bisect)
def common_unique_bisect(left, right):
    s_right = sorted(set(right))
    res = set()
    for x in set(left):
        pos = bisect.bisect_left(s_right, x)
        if pos < len(s_right) and s_right[pos] == x:
            res.add(x)
    return list(res)

# 7. Слияние отсортированных списков (Merge) — для уже отсортированных данных
def common_unique_merge_sorted(left, right):
    res = []
    i = j = 0
    n, m = len(left), len(right)
    last_added = None
    while i < n and j < m:
        if left[i] == right[j]:
            if left[i] != last_added:
                res.append(left[i])
                last_added = left[i]
            i += 1
            j += 1
        elif left[i] < right[j]:
            i += 1
        else:
            j += 1
    return res

# 8. Внешняя сортировка / Блочный подход (для малой памяти)
# Эмуляция разбиения на блоки
def common_unique_external(left, right, chunk_size=50000):
    res = set()
    for i in range(0, len(right), chunk_size):
        chunk_right = set(right[i:i+chunk_size])
        for j in range(0, len(left), chunk_size):
            chunk_left = set(left[j:j+chunk_size])
            res.update(chunk_left & chunk_right)
    return list(res)

def measure_common(func, left, right, repeat=3, is_sorted=False):
    best_t = float("inf")
    for _ in range(repeat):
        l_copy = left.copy()
        r_copy = right.copy()
        t0 = time.perf_counter()
        func(l_copy, r_copy)
        best_t = min(best_t, (time.perf_counter() - t0) * 1000.0)

    tracemalloc.start()
    l_copy = left.copy()
    r_copy = right.copy()
    func(l_copy, r_copy)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    return best_t, peak / 1024.0

def run_benchmarks_common():
    random.seed(42)
    data_1k_l = [random.randint(0, 10**9) for _ in range(1_000)]
    data_1k_r = [random.randint(0, 10**9) for _ in range(1_000)]
    
    data_100k_l = [random.randint(0, 10**9) for _ in range(100_000)]
    data_100k_r = [random.randint(0, 10**9) for _ in range(100_000)]
    
    # Отсортированные списки
    data_100k_l_sorted = sorted(data_100k_l)
    data_100k_r_sorted = sorted(data_100k_r)

    variants = [
        ("1. Перебор пар",         common_unique_bruteforce,     False),
        ("2. set & set",           common_unique_set,            False),
        ("3. Два указателя",       common_unique_two_pointers,   False),
        ("4. Counter / dict",      common_unique_counter,        False),
        ("5. Фильтр Блума",        common_unique_bloom,          False),
        ("6. Сортировка + bisect", common_unique_bisect,         False),
        ("7. Слияние сорт. списков", common_unique_merge_sorted, True),  
        ("8. Блочный (External)",  common_unique_external,       False),
    ]

    header = (f"{'Вариант':<28}{'1k/1k, мс':>12}{'100k/100k, мс':>16}"
              f"{'100k сорт, мс':>16}{'Память, КБ':>14}")
    print(header)
    print("-" * len(header))

    for name, fn, needs_sorted in variants:
        if name == "1. Перебор пар":
            t1, _ = measure_common(fn, data_1k_l, data_1k_r, repeat=1)
            t2_str = "— (слишком долго)"
            t3_str = "— (слишком долго)"
            _, mem = measure_common(fn, data_1k_l, data_1k_r, repeat=1)
        else:
            t1, _ = measure_common(fn, data_1k_l, data_1k_r)
            t2, _ = measure_common(fn, data_100k_l, data_100k_r)
            
            if needs_sorted:
                t3, mem = measure_common(fn, data_100k_l_sorted, data_100k_r_sorted)
            else:
                t3, mem = measure_common(fn, data_100k_l, data_100k_r)
                
            t2_str = f"{t2:.3f}"
            t3_str = f"{t3:.3f}"

        print(f"{name:<28}{t1:>12.3f}{t2_str:>16}{t3_str:>16}{mem:>14.2f}")

    print("\nПояснения:")
    print("  • Время — минимум из 3 прогонов (вариант 1 — 1 прогон).")
    print("  • Память — пик tracemalloc на наборе 100k/100k.")
    print("  • Вариант 7 использует отсортированные данные.")

if __name__ == "__main__":
    run_benchmarks_common()