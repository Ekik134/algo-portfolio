import time
import tracemalloc
import random
import hashlib
import bisect
from collections import Counter

# ---------------- Алгоритмы ----------------

def has_pair_sum_bruteforce(numbers, target):
    n = len(numbers)
    for i in range(n):
        for j in range(i + 1, n):
            if numbers[i] + numbers[j] == target:
                return True
    return False

def has_pair_sum_set(numbers, target):
    seen = set()
    for x in numbers:
        if target - x in seen:
            return True
        seen.add(x)
    return False

def has_pair_sum_two_pointers(numbers, target):
    s = sorted(numbers)
    l, r = 0, len(s) - 1
    while l < r:
        curr = s[l] + s[r]
        if curr == target:
            return True
        elif curr < target:
            l += 1
        else:
            r -= 1
    return False

def has_pair_sum_any(numbers, target):
    n = len(numbers)
    return any(numbers[i] + numbers[j] == target
               for i in range(n) for j in range(i + 1, n))

def has_pair_sum_bisect(numbers, target):
    s = sorted(numbers)
    for i, x in enumerate(s):
        need = target - x
        pos = bisect.bisect_left(s, need, i + 1)
        if pos < len(s) and s[pos] == need:
            return True
    return False

def has_pair_sum_counter(numbers, target):
    counts = Counter(numbers)
    for x in counts:
        need = target - x
        if need == x:
            if counts[x] >= 2:
                return True
        elif need in counts:
            return True
    return False

def has_pair_sum_bloom(numbers, target, m=1 << 20, k=3):
    bits = bytearray(m // 8)
    def positions(x):
        h = hashlib.md5(str(x).encode()).digest()
        for i in range(k):
            yield int.from_bytes(h[i*4:i*4+4], "little") % m
            
    for x in numbers:
        need = target - x
        ps = list(positions(need))
        if all(bits[p >> 3] & (1 << (p & 7)) for p in ps):
            return True
        px = list(positions(x))
        for p in px:
            bits[p >> 3] |= 1 << (p & 7)
    return False

def has_pair_sum_recursive(numbers, target):
    def check(arr, l, r):
        if l >= r:
            return False
        if arr[l] + arr[r] == target:
            return True
        if arr[l] + arr[r] < target:
            return check(arr, l + 1, r)
        else:
            return check(arr, l, r - 1)
            
    return check(sorted(numbers), 0, len(numbers) - 1)

# ---------------- Замеры ----------------

def measure_pair(func, numbers, target, repeat=3, inplace=False):
    best_t = float("inf")
    for _ in range(repeat):
        d = numbers.copy() if inplace else numbers
        t0 = time.perf_counter()
        func(d, target)
        best_t = min(best_t, (time.perf_counter() - t0) * 1000.0)

    tracemalloc.start()
    d = numbers.copy() if inplace else numbers
    func(d, target)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    
    return best_t, peak / 1024.0

def run_benchmarks_pair():
    random.seed(42)
    data_1k = [random.randint(0, 10**9) for _ in range(1_000)]
    data_100k = [random.randint(0, 10**9) for _ in range(100_000)]
    target = 10**9 

    variants = [
        ("1. Перебор пар",          has_pair_sum_bruteforce,    False, True),
        ("2. set + Two Sum",        has_pair_sum_set,           False, False),
        ("3. Два указателя",        has_pair_sum_two_pointers,  False, False),
        ("4. any + генератор",      has_pair_sum_any,           False, True),
        ("5. Сортировка + bisect",  has_pair_sum_bisect,        False, False),
        ("6. Counter / dict",       has_pair_sum_counter,       False, False),
        ("7. Фильтр Блума",         has_pair_sum_bloom,         False, False),
    ]

    header = f"{'Вариант':<28}{'n=1 000, мс':>14}{'n=100 000, мс':>16}{'Память, КБ':>14}"
    print(header)
    print("-" * len(header))

    for name, fn, inplace, skip_100k in variants:
        if fn in (has_pair_sum_bruteforce, has_pair_sum_any):
            t1, mem = measure_pair(fn, data_1k, target, repeat=1, inplace=inplace)
        else:
            t1, _ = measure_pair(fn, data_1k, target, repeat=3, inplace=inplace)

        if skip_100k:
            t2_str = "— (нет замера)"
            if fn not in (has_pair_sum_bruteforce, has_pair_sum_any):
                _, mem = measure_pair(fn, data_100k, target, repeat=1, inplace=inplace)
        else:
            t2, mem = measure_pair(fn, data_100k, target, repeat=3, inplace=inplace)
            t2_str = f"{t2:.3f}"

        print(f"{name:<28}{t1:>14.3f}{t2_str:>16}{mem:>14.2f}")

if __name__ == "__main__":
    run_benchmarks_pair()