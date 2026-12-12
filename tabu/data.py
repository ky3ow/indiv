# -*- coding: utf-8 -*-
"""Генерація тестових пакетів завдань і наборів VM (детермінована, за сідом)."""
import random

# типорозміри VM: відносна швидкість s_j (1.0 = еталонна машина).
# Ступені двійки + трудомісткості, кратні 10, дають цілі тривалості t_ij = p_i / s_j.
VM_TIERS = (0.5, 1.0, 2.0)

# три типи завдань: назва, діапазон тривалості на еталонній машині, колір
# тривалості всередині типу схожі та округляються до 2 с (демонстраційний масштаб)
TASK_TYPES = [
    ('відео',        (30, 44), '#4c72b0'),
    ('звіти',        (8, 16),  '#dd8452'),
    ('конвертація',  (2, 6),   '#55a868'),
]

# спільний сід для обох режимів; підібраний так, щоб і стартовий пакет,
# і перепланування у сценарії давали видиме покращення tabu search
# (рекорди встановлюються глибоко в пошуку – виходи з локального оптимуму)
DEFAULT_SEED = 98


def make_problem(counts=(4, 8, 12), m=6, seed=DEFAULT_SEED):
    """Пакет завдань трьох типів і набір із m VM.

    p_i – прогнозована трудомісткість завдання на еталонній машині (кратна 2),
    s_j – коефіцієнт відносної швидкості VM,
    types[i] – тип завдання (для кольору фішки).
    """
    rng = random.Random(seed)
    p, types = [], []
    for (name, (lo, hi), _), cnt in zip(TASK_TYPES, counts):
        for _ in range(cnt):
            p.append(int(round(rng.uniform(lo, hi) / 2.0) * 2))
            types.append(name)
    s = [rng.choice(VM_TIERS) for _ in range(m)]
    return p, s, types


def lower_bound(p, s):
    """Теоретична нижня межа Cmax:
    max(найдовше завдання на найшвидшій VM; ідеально рівний розподіл роботи)."""
    return max(max(p) / max(s), sum(p) / sum(s))


def times_matrix(p, s):
    """t_ij = p_i / s_j – фактична тривалість завдання i на VM j."""
    return [[pi / sj for sj in s] for pi in p]


def make_scenario(m=6, seed=DEFAULT_SEED):
    """Динамічний сценарій: стартовий беклог і хвилі надходжень.

    Повертає (p, s, types, groups), де groups – список (момент надходження,
    список індексів завдань); група з моментом 0 – початковий беклог.
    Календар і сід підібрані так, щоб стартове планування і батч о t = 24
    давали видиме покращення tabu search з рекордом глибоко в пошуку
    (старт LPT – локальний оптимум, пошук блукає плато і знаходить кращий
    план), а батчі о t = 12 і t = 36 – підтверджували відсутність покращень.
    """
    rng = random.Random(seed)

    def sample(name):
        for nm, (lo, hi), _ in TASK_TYPES:
            if nm == name:
                return int(round(rng.uniform(lo, hi) / 2.0) * 2)
        raise ValueError(name)

    spec = [
        (0,   [('відео', 4), ('звіти', 8), ('конвертація', 8)]),
        (12,  [('відео', 1), ('звіти', 2), ('конвертація', 2)]),
        (24,  [('відео', 2), ('звіти', 2), ('конвертація', 1)]),
        (36,  [('відео', 1), ('звіти', 2), ('конвертація', 2)]),
    ]
    p, types, groups = [], [], []
    for tau, wave in spec:
        ids = []
        for name, cnt in wave:
            for _ in range(cnt):
                p.append(sample(name))
                types.append(name)
                ids.append(len(p) - 1)
        groups.append((tau, ids))
    # гарантований набір швидкостей: дві повільні VM (0.5) і одна швидка (2.0)
    base = [0.5, 0.5, 1.0, 1.0, 1.0, 2.0]
    if m <= len(base):
        s = base[:m]
    else:
        s = base + [rng.choice(VM_TIERS) for _ in range(m - len(base))]
    return p, s, types, groups
