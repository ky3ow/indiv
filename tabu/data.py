# -*- coding: utf-8 -*-
"""Генерація тестових пакетів завдань і наборів VM (детермінована, за сідом)."""
import random

# типорозміри VM: відносна швидкість s_j (1.0 = еталонна машина)
VM_TIERS = (0.6, 0.8, 1.0, 1.25, 1.5, 2.0)


def make_problem(n=25, m=8, seed=1, sigma=0.9):
    """Пакет із n завдань і набір із m VM.

    p_i – прогнозована трудомісткість завдання на еталонній машині,
    s_j – коефіцієнт відносної швидкості VM.
    Тривалості – логнормальний розподіл (сигма керує нерівномірністю).
    """
    rng = random.Random(seed)
    p = [max(1, round(rng.lognormvariate(0.0, sigma) * 100)) for _ in range(n)]
    s = [rng.choice(VM_TIERS) for _ in range(m)]
    return p, s


def lower_bound(p, s):
    """Теоретична нижня межа Cmax:
    max(найдовше завдання на найшвидшій VM; ідеально рівний розподіл роботи)."""
    return max(max(p) / max(s), sum(p) / sum(s))


def times_matrix(p, s):
    """t_ij = p_i / s_j – фактична тривалість завдання i на VM j."""
    return [[pi / sj for sj in s] for pi in p]
