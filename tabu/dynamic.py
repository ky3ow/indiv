# -*- coding: utf-8 -*-
"""Динамічний сценарій оркестрації: надходження завдань і перепланування.

Модель:
  – на старті є беклог завдань; спочатку він видний у черзі надходжень;
  – розклад виконується в модельному часі;
  – у момент надходження нові завдання з'являються в черзі (окремий кадр),
    потім оркестратор перепланує: завдання, що виконуються, не перериваються
    (фіксовані), не розпочаті разом із новими перепланються TS-ом;
  – батч призначається одним кадром; нові завдання підсвічені рамкою
    (окрім першого планування беклогу – там нові всі);
    раціонале призначень – у зумі, клавіша Z.

Результат – список кадрів для покрокового показу.
"""
from .solver import tabu_search

FRAME_STEP = 1.0   # крок модельного часу між кадрами виконання


def run_scenario(p, s, t, types, groups, tenure=None, max_iter=200,
                 use_swap=True, patience=25, aspiration=True, cand_k=None,
                 use_tabu=True):
    """Імітує сценарій; повертає (frames, meta, summary)."""
    n, m = len(p), len(s)
    committed = {}   # i -> (машина, початок, кінець) за абсолютним часом
    frames = []
    summary = []
    runs = []         # підзадачі хвиль – для зуму (LPT + ітерації TS)
    cur_run = None

    def mk(tcur, comm=None, moved=None, fresh=None, queued=None, note='',
           cmax=None):
        return {'t': tcur,
                'committed': dict(committed if comm is None else comm),
                'moved': moved or set(), 'fresh': fresh or set(),
                'queued': queued or [],
                'note': note, 'cmax': cmax, 'run': cur_run}

    def plan(tasks, tau, busy):
        sub_p = [p[i] for i in tasks]
        sub_t = [t[i] for i in tasks]
        res = tabu_search(sub_p, s, sub_t, tenure=tenure,
                          max_iter=max_iter, use_swap=use_swap,
                          patience=patience, base_loads=busy,
                          aspiration=aspiration, cand_k=cand_k,
                          use_tabu=use_tabu)
        placements = {}
        for j in range(m):
            cur = tau + busy[j]
            for k, i in enumerate(tasks):
                if res['x'][k] == j:
                    placements[i] = (j, cur, cur + t[i][j])
                    cur += t[i][j]
        return placements, res

    cur_t = 0.0
    for gi, (tau, new_tasks) in enumerate(groups):
        # кадри виконання до моменту надходження
        while cur_t + FRAME_STEP < tau:
            cur_t += FRAME_STEP
            frames.append(mk(cur_t))

        # стан на момент tau: що виконується, що ще не почалось
        busy = [0.0] * m
        base_tasks = [None] * m   # j -> (глобальний id завдання, його тип)
        pending = []
        for i, (j, st, en) in list(committed.items()):
            if st <= tau < en:
                busy[j] = max(busy[j], en - tau)
                base_tasks[j] = (i, types[i])
            elif st >= tau:
                pending.append(i)
        old_machine = {i: committed[i][0] for i in pending}
        old_end = max((en for (_, _, en) in committed.values()), default=tau)

        tasks = sorted(pending) + list(new_tasks)
        placements, res = plan(tasks, tau, busy)

        # підзадача хвилі – для зуму; її видно вже на кадрі надходження
        sub_p = [p[i] for i in tasks]
        sub_t = [t[i] for i in tasks]
        runs.append({
            'history': res['history'], 'p': sub_p, 't': sub_t,
            'types': [types[i] for i in tasks], 'ids': list(tasks),
            'tau': tau, 'base': list(busy), 'base_tasks': base_tasks,
            'lpt': res['lpt_steps'], 'tenure': res['tenure'],
            'lb': max(sum(sub_p) / sum(s), max(sub_p) / max(s), max(busy)),
        })
        cur_run = len(runs) - 1

        # кадр надходження: нові завдання з'являються у черзі
        order = sorted(new_tasks, key=lambda i: -p[i])
        frames.append(mk(tau, queued=list(order),
                         note=(f'надходження {len(new_tasks)} завдань '
                               f'о t = {tau:g}')))

        for i in pending:
            del committed[i]
        committed.update(placements)
        moved = {i for i in pending if old_machine[i] != placements[i][0]}
        new_end = max(en for (_, _, en) in committed.values())

        if gi == 0:
            note = (f'початкове планування беклогу: {len(tasks)} завдань, '
                    f'планове завершення t = {new_end:g} '
                    f'(tabu: {res["iters_run"]} іт.)')
            # без підсвітки: на старті всі завдання нові – рамок забагато
            fresh = set()
        else:
            note = (f'надходження +{len(new_tasks)} о t = {tau:g}: '
                    f'переплановано {len(tasks)} (переміщено {len(moved)}), '
                    f'Cmax {old_end:g} \u2192 {new_end:g} '
                    f'(tabu: {res["iters_run"]} іт.)')
            fresh = set(new_tasks)
        summary.append(note)

        # батч призначається одним кадром
        frames.append(mk(tau, moved=moved, fresh=fresh,
                         queued=[], note=note, cmax=new_end))
        cur_t = tau

    # кадри до повного завершення
    final_end = max(en for (_, _, en) in committed.values())
    while cur_t + FRAME_STEP < final_end:
        cur_t += FRAME_STEP
        frames.append(mk(cur_t, cmax=final_end))
    frames.append(mk(final_end, cmax=final_end))

    arrivals = [(tau, len(ids)) for tau, ids in groups[1:]]
    meta = {'s': s, 'p': p, 'n': len(p), 'arrivals': arrivals,
            'final_end': final_end, 'm': len(s), 'runs': runs}
    return frames, meta, summary
