import hashlib
from collections import Counter
from itertools import groupby
import bisect
import time
import tracemalloc
import random

# 1. Полный перебор (Brute Force)
def count_distinct_bruteforce(numbers):
    distinct = []
    for x in numbers:
        if x not in distinct:
            distinct.append(x)
    return len(distinct)

# 2. Множество (set) — классический подход
def count_distinct_set(numbers):
    return len(set(numbers))

# 3. Сортировка + подсчет соседей (groupby)
def count_distinct_sorted(numbers):
    s = sorted(numbers)
    return sum(1 for _ in groupby(s))

# 4. Хеш-таблица частот (Counter / dict)
def count_distinct_counter(numbers):
    return len(Counter(numbers))

# 5. Фильтр Блума (вероятностный, малая память)
def count_distinct_bloom(numbers, m=1 << 24, k=3):
    bits = bytearray(m // 8)
    count = 0
    def positions(x):
        h = hashlib.md5(str(x).encode()).digest()
        for i in range(k):
            yield int.from_bytes(h[i*4:i*4+4], "little") % m
            
    for x in numbers:
        ps = list(positions(x))
        if not all(bits[p >> 3] & (1 << (p & 7)) for p in ps):
            count += 1
            for p in ps:
                bits[p >> 3] |= 1 << (p & 7)
    return count

# 6. HyperLogLog (вероятностный алгоритм оценки кардинальности)
def count_distinct_hll(numbers, b=10):
    m = 1 << b
    registers = [0] * m
    def hash_val(x):
        return int.from_bytes(hashlib.md5(str(x).encode()).digest()[:4], 'little')
        
    for x in numbers:
        h = hash_val(x)
        idx = h & (m - 1)
        w = h >> b
        # Позиция первого установленного бита
        rho = 1
        while (w & 1) == 0 and w > 0:
            rho += 1
            w >>= 1
        registers[idx] = max(registers[idx], rho)
        
    alpha = 0.7213 / (1 + 1.079 / m)
    harmonic_mean = sum(2.0**(-r) for r in registers)
    estimate = alpha * (m**2) / harmonic_mean
    return int(round(estimate))

# 7. Разбиение на файлы (Внешняя сортировка / External Sort)
# Эмуляция работы с малым объемом RAM
def count_distinct_external(numbers, num_buckets=10, bucket_size=20):
    # 1. Разбиваем на бакеты и сохраняем во временные списки (эмуляция файлов)
    buckets = [[] for _ in range(num_buckets)]
    for x in numbers:
        h = abs(hash(x)) % num_buckets
        buckets[h].append(x)
        
    # 2. Обрабатываем каждый бакет отдельно в памяти
    total_distinct = 0
    for b in buckets:
        # В реальности здесь была бы сортировка файла на диске
        b.sort()
        total_distinct += sum(1 for _ in groupby(b))
    return total_distinct

# 8. Сортировка + бинарный поиск (Bisect)
def count_distinct_bisect(numbers):
    distinct = []
    for x in numbers:
        pos = bisect.bisect_left(distinct, x)
        if pos == len(distinct) or distinct[pos] != x:
            distinct.insert(pos, x)
    return len(distinct)

def measure_distinct(func, numbers, repeat=3, inplace=False):
    best_t = float("inf")
    for _ in range(repeat):
        d = numbers.copy() if inplace else numbers
        t0 = time.perf_counter()
        func(d)
        best_t = min(best_t, (time.perf_counter() - t0) * 1000.0)

    tracemalloc.start()
    d = numbers.copy() if inplace else numbers
    func(d)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    return best_t, peak / 1024.0

def run_benchmarks_distinct():
    random.seed(42)
    data_1k = [random.randint(0, 10**9) for _ in range(1_000)]
    data_100k = [random.randint(0, 10**9) for _ in range(100_000)]
    
    # Специальный набор: 100k чисел, но значения только от 0 до 99
    data_100k_small = [random.randint(0, 99) for _ in range(100_000)]

    variants = [
        ("1. Перебор (list)",        count_distinct_bruteforce, True),
        ("2. set + len()",           count_distinct_set,        False),
        ("3. Сортировка + groupby",  count_distinct_sorted,     False),
        ("4. Counter / dict",        count_distinct_counter,    False),
        ("5. Фильтр Блума",          count_distinct_bloom,      False),
        ("6. HyperLogLog",           count_distinct_hll,        False),
        ("7. Внешняя сортировка",    count_distinct_external,   False),
        ("8. bisect + list",         count_distinct_bisect,     True), # Медленный, но концептуально другой
    ]

    header = f"{'Вариант':<28}{'n=1 000, мс':>14}{'n=100 000, мс':>16}{'n=100k (0..99), мс':>20}{'Память, КБ':>14}"
    print(header)
    print("-" * len(header))

    for name, fn, skip_100k in variants:
        if name in ("1. Перебор (list)", "8. bisect + list"):
            t1, _ = measure_distinct(fn, data_1k, repeat=1)
            t2_str = "— (слишком долго)"
            t3_str = "— (слишком долго)"
            _, mem = measure_distinct(fn, data_1k, repeat=1)
        else:
            t1, _ = measure_distinct(fn, data_1k)
            t2, _ = measure_distinct(fn, data_100k)
            t3, mem = measure_distinct(fn, data_100k_small)
            t2_str = f"{t2:.3f}"
            t3_str = f"{t3:.3f}"

        print(f"{name:<28}{t1:>14.3f}{t2_str:>16}{t3_str:>20}{mem:>14.2f}")

    print("\nПояснения:")
    print("  • Время — минимум из 3 прогонов (варианты 1 и 8 — 1 прогон из-за O(n²)).")
    print("  • Память — пик tracemalloc на наборе n=100k (0..99).")
    print("  • Фильтр Блума и HLL дают *приблизительное* количество (вероятностные алгоритмы).")

if __name__ == "__main__":
    run_benchmarks_distinct()