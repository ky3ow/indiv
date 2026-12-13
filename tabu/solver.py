# -*- coding: utf-8 -*-
"""Tabu search для статичного планування незалежних завдань на гетерогенних VM.

Розв'язок – вектор x: x[i] = номер VM завдання i.
Околиця – переміщення (move) одного завдання на іншу VM;
          додатково (use_swap=True) – обмін (swap) двох завдань між машинами.
Список заборонень – атрибути ходів із терміном дії tenure:
  move: пара (завдання, машина) – заборона повертати завдання на машину;
  swap: пара завдань – заборона повторного обміну тієї ж пари.
Критерій доступу: заборонений хід виконується, якщо покращує рекорд.
Кожна ітерація пишеться в history – це джерело для всіх візуалізацій.
"""


def lpt_assignment(p, s, t, base_loads=None):
    """Жадібне правило LPT: найдовше завдання – на машину з найранішим завершенням.

    base_loads – початкова зайнятість машин (час, який вони вже мають виконати).
    """
    n, m = len(p), len(s)
    x = [0] * n
    loads = list(base_loads) if base_loads is not None else [0.0] * m
    for i in sorted(range(n), key=lambda i: -p[i]):
        j = min(range(m), key=lambda j: loads[j] + t[i][j])
        x[i] = j
        loads[j] += t[i][j]
    return x, loads


def lpt_steps(p, s, t, base_loads=None):
    """Покрокова побудова LPT: по одному призначенню (для візуалізації).

    Повертає список словників – стан після кожного призначення:
    i, j – завдання і машина; x містить None для ще не розміщених завдань;
    loads_before – зайнятість машин до призначення (для раціонале).
    """
    n, m = len(p), len(s)
    x = [None] * n
    loads = list(base_loads) if base_loads is not None else [0.0] * m
    steps = []
    for i in sorted(range(n), key=lambda i: -p[i]):
        j = min(range(m), key=lambda j: loads[j] + t[i][j])
        before = list(loads)
        x[i] = j
        loads[j] += t[i][j]
        steps.append({'i': i, 'j': j, 'x': list(x), 'loads': list(loads),
                      'loads_before': before})
    return steps


def _cand_cmax(loads, t, i, a, b):
    """Cmax у разі перенесення завдання i з машини a на машину b (loads – стан до ходу)."""
    la = loads[a] - t[i][a]
    lb = loads[b] + t[i][b]
    c = 0.0
    for j in range(len(loads)):
        lj = la if j == a else (lb if j == b else loads[j])
        if lj > c:
            c = lj
    return c


def _swap_cmax(loads, t, i, k, a, b):
    """Cmax у разі обміну завдань i (машина a) і k (машина b) (loads – стан до ходу)."""
    la = loads[a] - t[i][a] + t[k][a]
    lb = loads[b] - t[k][b] + t[i][b]
    c = 0.0
    for j in range(len(loads)):
        lj = la if j == a else (lb if j == b else loads[j])
        if lj > c:
            c = lj
    return c


def tabu_search(p, s, t, tenure=None, max_iter=300, use_swap=True, patience=100,
                base_loads=None, aspiration=True, cand_k=None, use_tabu=True):
    """Виконує пошук; повертає результат із повним логом ітерацій.

    Зупинка: ліміт max_iter ітерацій або відсутність покращення рекорду
    протягом patience ітерацій поспіль.
    base_loads – початкова зайнятість машин (для перепланування беклогу).
    aspiration – критерій доступу: заборонений хід допускається, якщо він
    покращує рекорд (False – заборонені ходи не виконуються ніколи).
    cand_k – розмір околиці: за ітерацію ходи розглядаються лише для
    K найбільших завдань (None – повна околиця, усі завдання).
    use_tabu – False – без ітерацій пошуку (режим порівняння з базовим
    методом: на кожній хвилі лишається LPT-розклад).
    """
    n, m = len(p), len(s)
    if tenure is None:
        tenure = max(1, (n + m) // 2)

    # обмежена околиця: кандидати на переміщення/обмін – K найбільших завдань
    if cand_k is None or cand_k >= n:
        cand_tasks = list(range(n))
    else:
        cand_tasks = sorted(range(n), key=lambda i: -p[i])[:cand_k]

    steps = lpt_steps(p, s, t, base_loads)
    if steps:
        x = list(steps[-1]['x'])
        loads = list(steps[-1]['loads'])
    else:
        x, loads = [], list(base_loads or [0.0] * m)
    cur = best = max(loads)
    best_x, best_loads = list(x), list(loads)
    tabu = {}

    history = [{
        'it': 0, 'x': list(x), 'loads': list(loads), 'kind': None, 'move': None,
        'cmax': cur, 'best': best, 'delta': 0.0,
        'candidates': None, 'blocked': 0, 'aspiration': False,
    }]

    if not use_tabu:
        # порівняння з базовим методом: без ітерацій пошуку, лишається LPT
        return {
            'x': best_x, 'loads': best_loads, 'cmax': best,
            'lpt_cmax': history[0]['cmax'], 'history': history,
            'lpt_steps': steps,
            'tenure': tenure, 'iters_run': 0, 'use_swap': use_swap,
        }

    def forbidden_left(key, it):
        return tabu.get(key, 0) - it

    best_it = 0
    for it in range(1, max_iter + 1):
        if it - best_it > patience:
            break  # критерій зупинки: давно не було покращення рекорду
        chosen = None   # (cmax, kind, дані ходу, заборонений)
        forbidden_cnt = 0

        # --- кандидати move ---
        for i in cand_tasks:
            a = x[i]
            for b in range(m):
                if b == a:
                    continue
                c = _cand_cmax(loads, t, i, a, b)
                left = forbidden_left((i, b), it)
                forbidden = left > 0
                if forbidden:
                    forbidden_cnt += 1
                    if not aspiration or c >= best:
                        continue
                if chosen is None or c < chosen[0]:
                    chosen = (c, 'move', (i, a, b), forbidden)

        # --- кандидати swap ---
        if use_swap:
            for ai in range(len(cand_tasks)):
                i = cand_tasks[ai]
                a = x[i]
                for k in cand_tasks[ai + 1:]:
                    b = x[k]
                    if a == b:
                        continue
                    c = _swap_cmax(loads, t, i, k, a, b)
                    # заборона ведеться на невпорядковану пару завдань
                    key = ('swap', i, k) if i < k else ('swap', k, i)
                    left = forbidden_left(key, it)
                    forbidden = left > 0
                    if forbidden:
                        forbidden_cnt += 1
                        if not aspiration or c >= best:
                            continue
                    if chosen is None or c < chosen[0]:
                        chosen = (c, 'swap', (i, k, a, b), forbidden)

        if chosen is None:
            break

        c, kind, data, was_forbidden = chosen
        prev_cmax = cur
        pre_x = list(x)          # стан до ходу – для панелі кандидатів
        if kind == 'move':
            i, a, b = data
            x[i] = b
            loads[a] -= t[i][a]
            loads[b] += t[i][b]
            tabu[(i, a)] = it + tenure - 1
        else:
            i, k, a, b = data
            x[i], x[k] = b, a
            loads[a] += -t[i][a] + t[k][a]
            loads[b] += -t[k][b] + t[i][b]
            tabu[('swap', i, k)] = it + tenure - 1
        cur = c

        if cur < best:
            best, best_x, best_loads = cur, list(x), list(loads)
            best_it = it

        # кандидати обраного ходу (стан до нього) – для панелі обґрунтування
        pre_loads = list(loads)
        if kind == 'move':
            i, a, b = data
            pre_loads[a] += t[i][a]
            pre_loads[b] -= t[i][b]
            cands = []
            for b2 in range(m):
                if b2 == a:
                    continue
                left = forbidden_left((i, b2), it)
                cands.append({
                    'label': f'VM{b2 + 1}', 'ref': b2,
                    'cmax': _cand_cmax(pre_loads, t, i, a, b2),
                    'chosen': b2 == b, 'forbidden': left > 0, 'left': max(0, left),
                })
        else:
            i, k, a, b = data
            pre_loads[a] += t[i][a] - t[k][a]
            pre_loads[b] += t[k][b] - t[i][b]
            raw = []
            for k2 in range(n):
                if k2 == i or pre_x[k2] == a:
                    continue
                b2 = pre_x[k2]
                key = ('swap', i, k2) if i < k2 else ('swap', k2, i)
                left = forbidden_left(key, it)
                raw.append({
                    'label': f'#{k2}', 'ref': k2,
                    'cmax': _swap_cmax(pre_loads, t, i, k2, a, b2),
                    'chosen': k2 == k, 'forbidden': left > 0, 'left': max(0, left),
                })
            raw.sort(key=lambda d: d['cmax'])
            cands = raw[:10]

        history.append({
            'it': it, 'x': list(x), 'loads': list(loads), 'kind': kind, 'move': data,
            'cmax': cur, 'best': best, 'delta': cur - prev_cmax,
            'candidates': cands, 'blocked': forbidden_cnt,
            'aspiration': was_forbidden,
        })

    return {
        'x': best_x, 'loads': best_loads, 'cmax': best,
        'lpt_cmax': history[0]['cmax'], 'history': history,
        'lpt_steps': steps,
        'tenure': tenure, 'iters_run': history[-1]['it'], 'use_swap': use_swap,
    }
