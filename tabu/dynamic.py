# -*- coding: utf-8 -*-
"""Динамічний сценарій оркестрації: надходження завдань і перепланування.

Модель:
  – на старті є беклог завдань; спочатку він видний у черзі надходжень;
  – розклад виконується в модельному часі;
  – у момент надходження нові завдання з'являються в черзі (окремий кадр),
    потім оркестратор перепланує: завдання, що виконуються, не перериваються
    (фіксовані), не розпочаті разом із новими перепланються TS-ом;
  – планування хвилі показується покроково: по одному завданню з черги,
    для кожного – панель-раціонале (час завершення на кожній VM).

Результат – список кадрів для покрокового показу.
"""
from .solver import tabu_search

FRAME_STEP = 1.0   # крок модельного часу між кадрами виконання
QUEUE_CHIP_H = 3.0  # висота фішки в черзі (черга не є віссю часу)


def run_scenario(p, s, t, types, groups, tenure=None, max_iter=200, patience=25):
    """Імітує сценарій; повертає (frames, meta, summary)."""
    n, m = len(p), len(s)
    committed = {}   # i -> (машина, початок, кінець) за абсолютним часом
    frames = []
    summary = []
    runs = []         # підзадачі хвиль – для зуму в ітерації TS
    last_pan = {'kind': 'none'}
    cur_run = None

    def mk(tcur, comm=None, moved=None, queued=None, arrows=None,
           note='', cmax=None, pan=None):
        return {'t': tcur,
                'committed': dict(committed if comm is None else comm),
                'moved': moved or set(), 'queued': queued or [],
                'arrows': arrows or {}, 'panel': pan or last_pan,
                'note': note, 'cmax': cmax, 'run': cur_run}

    def plan(tasks, tau, busy):
        sub_p = [p[i] for i in tasks]
        sub_t = [t[i] for i in tasks]
        res = tabu_search(sub_p, s, sub_t, tenure=tenure,
                          max_iter=max_iter, patience=patience,
                          base_loads=busy)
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

        # підзадача хвилі – для зуму в ітерації tabu search; її видно вже
        # на кадрі надходження (в зум потрапляємо, коли черга з'явилась)
        sub_p = [p[i] for i in tasks]
        sub_t = [t[i] for i in tasks]
        runs.append({
            'history': res['history'], 'p': sub_p, 't': sub_t,
            'types': [types[i] for i in tasks], 'ids': list(tasks),
            'tau': tau, 'base': list(busy), 'base_tasks': base_tasks,
            'lpt': res['lpt_steps'],
            'lb': max(sum(sub_p) / sum(s), max(sub_p) / max(s), max(busy)),
        })
        cur_run = len(runs) - 1

        # кадр надходження: нові завдання з'являються у черзі
        queue_pos = {}
        yq = 0.0
        for i in new_tasks:
            queue_pos[i] = yq
            yq += QUEUE_CHIP_H
        frames.append(mk(tau,
                         queued=[(i, queue_pos[i]) for i in new_tasks],
                         note=f'надходження {len(new_tasks)} завдань о t = {tau:g}'))

        for i in pending:
            del committed[i]
        committed.update(placements)
        moved = {i for i in pending if old_machine[i] != placements[i][0]}
        new_end = max(en for (_, _, en) in committed.values())

        # раціонале: для завдання i – час завершення в кінці черги кожної VM
        # (щодо повного фінального плану цієї хвилі)
        def bars_for(i):
            c = committed[i][0]
            out = []
            for j in range(m):
                if j == c:
                    out.append((j, committed[i][2], True))
                else:
                    endj = max((en for (jj, _, en) in committed.values() if jj == j),
                               default=tau)
                    out.append((j, endj + t[i][j], False))
            return out

        # покрокове планування: по одному завданню з черги (від найбільшого)
        wave_tasks = list(new_tasks)
        base_committed = {i: c for i, c in committed.items() if i not in wave_tasks}
        order = sorted(wave_tasks, key=lambda i: -p[i])
        placed = set()
        for k in order:
            placed.add(k)
            partial = dict(base_committed)
            partial.update({i: committed[i] for i in placed})
            pan = {'kind': 'rationale', 'task': k, 'bars': bars_for(k),
                   'cmax_old': old_end if gi > 0 else None,
                   'cmax_new': new_end, 'iters': res['iters_run']}
            last_pan = pan
            frames.append(mk(tau, comm=partial, moved=moved,
                             queued=[(i, queue_pos[i]) for i in wave_tasks
                                     if i not in placed],
                             arrows={k: queue_pos[k]}, cmax=new_end, pan=pan))

        if gi == 0:
            note = (f'початкове планування беклогу: {len(tasks)} завдань, '
                    f'планове завершення t = {new_end:g} '
                    f'(tabu: {res["iters_run"]} іт.)')
        else:
            note = (f'надходження +{len(new_tasks)} о t = {tau:g}: '
                    f'переплановано {len(tasks)} (переміщено {len(moved)}), '
                    f'Cmax {old_end:g} \u2192 {new_end:g} '
                    f'(tabu: {res["iters_run"]} іт.)')
        summary.append(note)
        cur_t = tau

    # кадри до повного завершення
    final_end = max(en for (_, _, en) in committed.values())
    while cur_t + FRAME_STEP < final_end:
        cur_t += FRAME_STEP
        frames.append(mk(cur_t, cmax=final_end))
    frames.append(mk(final_end, cmax=final_end))

    arrivals = [(tau, len(ids)) for tau, ids in groups[1:]]
    queue_h = max(len(ids) for _, ids in groups) * QUEUE_CHIP_H + 2 * QUEUE_CHIP_H
    meta = {'s': s, 'p': p, 'n': len(p), 'arrivals': arrivals,
            'final_end': final_end, 'm': len(s), 'queue_h': queue_h,
            'runs': runs}
    return frames, meta, summary
