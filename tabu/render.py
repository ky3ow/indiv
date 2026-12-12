# -*- coding: utf-8 -*-
"""Рендер кадру ітерації: вертикальні колонки-VM з фішками завдань,
збіжність, кандидати ходу.

Одна функція draw_frame малює кадр за записом логу – її використовують
і покроковий режим, і експорт стоп-кадрів для звіту.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from .data import TASK_TYPES
from .dynamic import QUEUE_CHIP_H

COL_W = 1.0      # ширина колонки VM
COL_GAP = 0.4    # зазор між колонками
TYPE_COLOR = {name: color for name, _, color in TASK_TYPES}


def chip_label(axis, xc, y, dur, label, right_x=None, dim=False):
    """Номер завдання всередині фішки (для малих – праворуч у зазорі).

    dim – виконане завдання: фішка притлумлена, номер теж.
    """
    if dur >= 12:
        axis.text(xc, y + dur / 2, str(label), ha='center', va='center',
                  fontsize=6.5, color='0.45' if dim else 'white',
                  fontweight='bold')
    elif dur >= 4:
        axis.text(xc, y + dur / 2, str(label), ha='center', va='center',
                  fontsize=5, color='0.45' if dim else 'white',
                  fontweight='bold')
    elif right_x is not None:
        axis.text(right_x, y + dur / 2, str(label), ha='left', va='center',
                  fontsize=5, color='0.55' if dim else '0.15')


def draw_frame(fig, log, idx, p, s, t, lb, types, xmax=None, ids=None, hint=None,
               base=None, base_tasks=None):
    """Малює кадр ітерації idx у fig (фігура очищається).

    ids – відображення локальних індексів підзадачі на глобальні id завдань
    (для зуму в перепланування із сценарію); hint – свій рядок підказки внизу;
    base/base_tasks – зайнятість машин і виконувані завдання (для зуму
    перепланування: як LPT-кадри, щоб було видно, що не переривається).
    """
    fig.clear()
    entry = log[idx]
    m = len(s)
    if xmax is None:
        xmax = max(e['cmax'] for e in log) * 1.02
    if base is None:
        base = [0.0] * m
    disp = ids.__getitem__ if ids is not None else (lambda i: i)

    ax_b = fig.add_axes([0.03, 0.06, 0.48, 0.80])
    ax_c = fig.add_axes([0.56, 0.53, 0.40, 0.33])
    ax_k = fig.add_axes([0.56, 0.10, 0.40, 0.33])

    # ================= панель 1: колонки-VM =================
    x = entry['x']
    loads = entry['loads']
    moved = entry['move']
    if entry['kind'] == 'move':
        hi = {moved[0]}
    elif entry['kind'] == 'swap':
        hi = {moved[0], moved[1]}
    else:
        hi = set()

    total_w = m * (COL_W + COL_GAP) - COL_GAP
    for j in range(m):
        x0 = j * (COL_W + COL_GAP)
        ax_b.add_patch(Rectangle((x0, 0), COL_W, xmax, fill=False,
                                 lw=1.8, edgecolor='0.25'))
        ax_b.text(x0 + COL_W / 2, -xmax * 0.025, f'VM{j + 1}\ns={s[j]:g}',
                  ha='center', va='top', fontsize=9)
        start = 0.0
        if base[j] > 0:
            ax_b.add_patch(Rectangle((x0 + 0.07, 0), COL_W - 0.14, base[j],
                                     facecolor=TYPE_COLOR[base_tasks[j][1]]
                                     if base_tasks and base_tasks[j] else '0.8',
                                     edgecolor='0.5', hatch='//', lw=0.5,
                                     alpha=0.45))
            gid = base_tasks[j][0] if base_tasks and base_tasks[j] else None
            if gid is not None and base[j] >= 2:
                ax_b.text(x0 + COL_W / 2, base[j] / 2, f'#{gid}',
                          ha='center', va='center', fontsize=6.5,
                          color='0.15', fontweight='bold')
            start = base[j]
        for i in range(len(x)):
            if x[i] != j:
                continue
            dur = t[i][j]
            is_moved = i in hi
            ax_b.add_patch(Rectangle((x0 + 0.07, start), COL_W - 0.14, dur,
                                     facecolor=TYPE_COLOR[types[i]],
                                     edgecolor='red' if is_moved else '0.35',
                                     lw=2.2 if is_moved else 0.6,
                                     alpha=0.95))
            if dur >= 1:
                chip_label(ax_b, x0 + COL_W / 2, start, dur, disp(i),
                           right_x=x0 + COL_W + 0.06)
            start += dur
        ax_b.text(x0 + COL_W / 2, loads[j] + xmax * 0.012, f'{loads[j]:g}',
                  ha='center', va='bottom', fontsize=9, color='0.25')

    ax_b.axhline(lb, color='green', ls='--', lw=1.4)
    ax_b.axhline(entry['cmax'], color='red', lw=1.4)
    if entry['cmax'] > lb + 1e-9:
        ax_b.axhspan(lb, entry['cmax'], color='red', alpha=0.07)
    ax_b.text(total_w + 0.18, entry['cmax'], 'Cmax', color='red',
              fontsize=9, va='center')
    ax_b.text(total_w + 0.18, lb, 'LB', color='green', fontsize=9, va='center')
    ax_b.set_xlim(-0.25, total_w + 0.95)
    ax_b.set_ylim(xmax * 1.10, -xmax * 0.09)  # час іде вниз
    ax_b.set_xticks([])
    ax_b.set_ylabel('час виконання')
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c) for _, _, c in TASK_TYPES]
    handles.append(plt.Rectangle((0, 0), 1, 1, facecolor='white',
                                 edgecolor='red', lw=2))
    labels = [name for name, _, _ in TASK_TYPES] + ['хід цієї ітерації']
    ax_b.legend(handles=handles, labels=labels,
                loc='lower right', fontsize=8, framealpha=0.9)
    ax_b.set_title('Розподіл завдань між VM (ітерація %d)\n'
                   'червона рамка – завдання, переміщене на цій ітерації' % idx,
                   fontsize=10)

    # ================= панель 2: збіжність =================
    xs = [e['it'] for e in log[:idx + 1]]
    cur = [e['cmax'] for e in log[:idx + 1]]
    bst = [e['best'] for e in log[:idx + 1]]
    ax_c.plot(xs, cur, color='0.55', lw=1.2, label='поточний Cmax')
    ax_c.plot(xs, bst, color='green', lw=1.8, label='рекордний Cmax')
    ax_c.axhline(lb, color='green', ls='--', lw=1)
    ax_c.axvline(idx, color='red', lw=1, alpha=0.6)
    ax_c.set_xlim(0, max(1, len(log) - 1))
    ax_c.set_ylim(lb * 0.97, max(e['cmax'] for e in log) * 1.05)
    ax_c.set_xlabel('ітерація')
    ax_c.set_ylabel('Cmax')
    ax_c.set_title('Збіжність', fontsize=11)
    ax_c.legend(fontsize=8, loc='lower right')

    # ================= панель 3: кандидати ходу =================
    if entry['kind'] is None:
        ax_k.text(0.5, 0.5, 'Початковий розклад\n(жадібне правило LPT)',
                  ha='center', va='center', fontsize=12, transform=ax_k.transAxes)
        ax_k.set_xticks([])
        ax_k.set_yticks([])
        ax_k.set_title('Обґрунтування ходу', fontsize=11)
    else:
        cands = entry['candidates']
        if ids is not None:
            if entry['kind'] == 'move':
                labels = [f'VM{cd["ref"] + 1}' for cd in cands]
            else:
                labels = [f'#{disp(cd["ref"])}' for cd in cands]
        else:
            labels = [cd['label'] for cd in cands]
        heights = [cd['cmax'] for cd in cands]
        colors = ['green' if cd['chosen'] else
                  ('0.75' if cd['forbidden'] else '#9ecae1') for cd in cands]
        bars = ax_k.bar(labels, heights, color=colors, edgecolor='0.3', lw=0.6)
        for cd, bar in zip(cands, bars):
            if cd['forbidden']:
                bar.set_hatch('///')
                ax_k.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                          f'табу {cd["left"]}', ha='center', va='bottom',
                          fontsize=7, color='0.3')
        ax_k.axhline(entry['best'], color='green', ls='--', lw=1, label='рекорд')
        ax_k.axhline(entry['cmax'], color='red', lw=1, alpha=0.6,
                     label='Cmax після ходу')
        ax_k.set_ylabel('Cmax кандидата')
        if entry['kind'] == 'move':
            i, a, b = entry['move']
            note = f'хід: завдання #{disp(i)} VM{a + 1} \u2192 VM{b + 1}  (\u0394Cmax = {entry["delta"]:+.1f})'
        else:
            i, k, a, b = entry['move']
            note = (f'обмін: #{disp(i)} (VM{a + 1}) \u2194 #{disp(k)} (VM{b + 1})  '
                    f'(\u0394Cmax = {entry["delta"]:+.1f})')
        if entry['aspiration']:
            note += '\nспрацював критерій доступу'
        ax_k.set_title(note, fontsize=9)
        ax_k.legend(fontsize=7, loc='lower right')
        ax_k.set_ylim(lb * 0.98, max(heights) * 1.03)

    # ================= заголовок кадру =================
    eq = abs(entry['cmax'] - entry['best']) < 1e-9
    fig.suptitle(
        f'Ітерація {idx}/{len(log) - 1}    '
        f'поточний Cmax = {entry["cmax"]:g}    '
        f'рекорд = {entry["best"]:g}    '
        f'нижня межа LB = {lb:.1f}    '
        f'заблокованих ходів: {entry["blocked"]}'
        + ('    [поточний = рекорд: саме цей розклад застосовано]' if eq else ''),
        fontsize=11, y=0.97)
    fig.text(0.03, 0.005,
             hint if hint else
             'пробіл: пуск/пауза · \u2192/\u2190: крок · \u2191/\u2193: швидкість · Home: початок · E: виконати фінальний розклад',
             fontsize=8, color='0.35')


def draw_execution_frame(fig, x, loads, p, s, t, lb, types, tcur, cmax):
    """Кадр програвання фінального розкладу в модельному часі tcur.

    Фішки над курсором – виконані (погаслені), під курсором – ще не початі,
    перетинає курсор – виконується зараз.
    """
    fig.clear()
    m = len(s)
    xmax = cmax * 1.06

    ax_b = fig.add_axes([0.03, 0.06, 0.58, 0.82])
    ax_i = fig.add_axes([0.66, 0.25, 0.31, 0.45])

    total_w = m * (COL_W + COL_GAP) - COL_GAP
    done = 0
    running = 0
    for j in range(m):
        x0 = j * (COL_W + COL_GAP)
        ax_b.add_patch(Rectangle((x0, 0), COL_W, xmax, fill=False,
                                 lw=1.8, edgecolor='0.25'))
        ax_b.text(x0 + COL_W / 2, -xmax * 0.02, f'VM{j + 1}\ns={s[j]:g}',
                  ha='center', va='top', fontsize=9)
        start = 0.0
        for i in range(len(x)):
            if x[i] != j:
                continue
            dur = t[i][j]
            finished = tcur >= start + dur
            active = (not finished) and tcur >= start
            if finished:
                done += 1
            if active:
                running += 1
            face = TYPE_COLOR[types[i]]
            ax_b.add_patch(Rectangle((x0 + 0.07, start), COL_W - 0.14, dur,
                                     facecolor=face,
                                     alpha=0.35 if finished else 0.95,
                                     edgecolor='black' if active else '0.35',
                                     lw=1.8 if active else 0.6))
            if dur >= 1:
                chip_label(ax_b, x0 + COL_W / 2, start, dur, i,
                           right_x=x0 + COL_W + 0.06, dim=finished)
            start += dur
        ax_b.text(x0 + COL_W / 2, loads[j] + xmax * 0.012, f'{loads[j]:g}',
                  ha='center', va='bottom', fontsize=9, color='0.25')

    ax_b.axhline(cmax, color='red', lw=1.4)
    ax_b.text(total_w + 0.18, cmax, 'Cmax', color='red', fontsize=9, va='center')
    ax_b.axhline(tcur, color='#08519c', lw=2)
    ax_b.text(total_w + 0.18, tcur, f't = {tcur:g} с',
              color='#08519c', fontsize=9, va='center')
    ax_b.set_xlim(-0.25, total_w + 1.3)
    ax_b.set_ylim(xmax * 1.10, -xmax * 0.09)
    ax_b.set_xticks([])
    ax_b.set_ylabel('час виконання')
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c) for _, _, c in TASK_TYPES]
    ax_b.legend(handles=handles, labels=[n for n, _, _ in TASK_TYPES],
                loc='lower right', fontsize=8, framealpha=0.9)
    ax_b.set_title('Виконання фінального розкладу в модельному часі\n'
                   'курсор t – поточний момент; погаслі фішки – вже виконані',
                   fontsize=10)

    share = tcur / cmax * 100 if cmax else 0
    ax_i.axis('off')
    lines = [
        f'модельний час:  t = {tcur:g} с',
        f'прогрес: {share:.0f} %',
        '',
        f'виконано завдань: {done}/{len(p)}',
        f'виконується зараз: {running}',
        '',
        f'Cmax (кінець пакету) = {cmax:g} с',
        f'LB = {lb:g} с',
    ]
    if tcur >= cmax:
        lines += ['', 'усі завдання виконано –', 'пакет завершено']
    ax_i.text(0.0, 0.5, '\n'.join(lines), fontsize=12, va='center')

    fig.suptitle('Програвання фінального розкладу', fontsize=12, y=0.96)
    fig.text(0.03, 0.005,
             'пробіл: пуск/пауза · \u2192/\u2190: ±30 с · Home: з початку · E: назад до пошуку',
             fontsize=8, color='0.35')


def draw_lpt_frame(fig, step, p, s, t, lb, types, xmax, ids, k, n, base,
                   base_tasks=None, hint=None):
    """Кадр покрокової побудови стартового розкладу за правилом LPT.

    step None – порожній старт (машина вільна або зайнята поточним завданням,
    base[j]); інакше – словник кроку з lpt_steps (стан після призначення).
    Праворуч два графіки, як у кадрі ітерацій: зверху – черга завдань
    (горизонтальна смуга, за спаданням p), знизу – раціонале призначення.
    """
    fig.clear()
    m = len(s)
    disp = ids.__getitem__ if ids is not None else (lambda i: i)
    n_tasks = len(p)
    if step is None:
        x = [None] * n_tasks
        loads = list(base)
    else:
        x = step['x']
        loads = step['loads']

    ax_b = fig.add_axes([0.03, 0.06, 0.48, 0.80])
    ax_q = fig.add_axes([0.56, 0.53, 0.40, 0.33])
    ax_k = fig.add_axes([0.56, 0.10, 0.40, 0.33])

    # ================= панель 1: колонки-VM =================
    total_w = m * (COL_W + COL_GAP) - COL_GAP
    for j in range(m):
        x0 = j * (COL_W + COL_GAP)
        ax_b.add_patch(Rectangle((x0, 0), COL_W, xmax, fill=False,
                                 lw=1.8, edgecolor='0.25'))
        ax_b.text(x0 + COL_W / 2, -xmax * 0.025, f'VM{j + 1}\ns={s[j]:g}',
                  ha='center', va='top', fontsize=9)
        start = 0.0
        if base[j] > 0:
            ax_b.add_patch(Rectangle((x0 + 0.07, 0), COL_W - 0.14, base[j],
                                     facecolor=TYPE_COLOR[base_tasks[j][1]]
                                     if base_tasks and base_tasks[j] else '0.8',
                                     edgecolor='0.5', hatch='//', lw=0.5,
                                     alpha=0.45))
            gid = base_tasks[j][0] if base_tasks and base_tasks[j] else None
            if gid is not None and base[j] >= 2:
                ax_b.text(x0 + COL_W / 2, base[j] / 2, f'#{gid}',
                          ha='center', va='center', fontsize=6.5,
                          color='0.15', fontweight='bold')
            start = base[j]
        for i in range(n_tasks):
            if x[i] != j:
                continue
            dur = t[i][j]
            is_new = step is not None and i == step['i']
            ax_b.add_patch(Rectangle((x0 + 0.07, start), COL_W - 0.14, dur,
                                     facecolor=TYPE_COLOR[types[i]],
                                     edgecolor='red' if is_new else '0.35',
                                     lw=2.2 if is_new else 0.6, alpha=0.95))
            if dur >= 1:
                chip_label(ax_b, x0 + COL_W / 2, start, dur, disp(i),
                           right_x=x0 + COL_W + 0.06)
            start += dur
        ax_b.text(x0 + COL_W / 2, max(loads[j], base[j]) + xmax * 0.012,
                  f'{loads[j]:g}', ha='center', va='bottom', fontsize=9,
                  color='0.25')

    cur = max(loads)
    ax_b.axhline(lb, color='green', ls='--', lw=1.4)
    ax_b.axhline(cur, color='red', lw=1.4)
    ax_b.text(total_w + 0.18, cur, 'Cmax', color='red', fontsize=9, va='center')
    ax_b.text(total_w + 0.18, lb, 'LB', color='green', fontsize=9, va='center')
    ax_b.set_xlim(-0.25, total_w + 0.95)
    ax_b.set_ylim(xmax * 1.10, -xmax * 0.09)
    ax_b.set_xticks([])
    ax_b.set_ylabel('час виконання')
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c) for _, _, c in TASK_TYPES]
    handles.append(plt.Rectangle((0, 0), 1, 1, facecolor='white',
                                 edgecolor='red', lw=2))
    labels = [name for name, _, _ in TASK_TYPES] + ['призначене зараз']
    ax_b.legend(handles=handles, labels=labels,
                loc='lower right', fontsize=8, framealpha=0.9)
    ax_b.set_title(f'Побудова стартового розкладу за LPT (крок {k}/{n})\n'
                   'завдання беруться за спаданням тривалості',
                   fontsize=10)

    # ================= панель 2: черга завдань =================
    remaining = [i for i in sorted(range(n_tasks), key=lambda i: -p[i])
                 if x[i] is None]
    if not remaining:
        ax_q.text(0.5, 0.5, 'черга порожня – стартовий розклад готово',
                  ha='center', va='center', fontsize=12,
                  transform=ax_q.transAxes)
        ax_q.set_xticks([])
        ax_q.set_yticks([])
        ax_q.set_title('черга завдань', fontsize=10)
    else:
        total = sum(p[i] for i in remaining)
        cx = 0.0
        for qi, i in enumerate(remaining):
            nxt = qi == 0
            w = p[i]
            ax_q.add_patch(Rectangle((cx, 0.1), w, 0.8,
                                     facecolor=TYPE_COLOR[types[i]],
                                     edgecolor='red' if nxt else '0.35',
                                     lw=2.0 if nxt else 0.6, alpha=0.95))
            if w >= total * 0.06:
                ax_q.text(cx + w / 2, 0.5, f'#{disp(i)}\np={p[i]:g}',
                          ha='center', va='center', fontsize=6,
                          color='white', fontweight='bold')
            cx += w
        ax_q.set_xlim(-total * 0.02, total * 1.02)
        ax_q.set_ylim(0, 1)
        ax_q.set_xticks([])
        ax_q.set_yticks([])
        ax_q.set_title('черга завдань (за спаданням p), обведене – наступне',
                       fontsize=10)

    # ================= панель 3: раціонале призначення =================
    if step is None:
        ax_k.text(0.5, 0.5,
                  'Старт: VM виконують поточні завдання (штрихування)\n'
                  'з черги береться найдовше завдання',
                  ha='center', va='center', fontsize=12, transform=ax_k.transAxes)
        ax_k.set_xticks([])
        ax_k.set_yticks([])
        ax_k.set_title('Обґрунтування призначення', fontsize=11)
    else:
        i, a = step['i'], step['j']
        before = step['loads_before']
        heights = [before[j] + t[i][j] for j in range(m)]
        labels = [f'VM{j + 1}' for j in range(m)]
        colors = ['green' if j == a else '#9ecae1' for j in range(m)]
        bars = ax_k.bar(labels, heights, color=colors, edgecolor='0.3', lw=0.6)
        for j, bar in enumerate(bars):
            ax_k.text(bar.get_x() + bar.get_width() / 2, bar.get_height(),
                      f'{heights[j]:g}', ha='center', va='bottom',
                      fontsize=8, color='0.25')
        ax_k.set_ylabel('завершення, якщо поставити сюди')
        ax_k.set_title(f'завдання #{disp(i)} (p = {p[i]:g}) → VM{a + 1}: '
                       'завершення найраніше', fontsize=10)
        ax_k.set_ylim(0, max(heights) * 1.12)

    # ================= заголовок кадру =================
    if step is None:
        head = f'LPT: старт    поточний Cmax = {max(base):g}    LB = {lb:.1f}'
    else:
        head = (f'LPT: крок {k}/{n}    '
                f'поточний Cmax = {max(loads):g}    LB = {lb:.1f}')
    fig.suptitle(head, fontsize=11, y=0.97)
    fig.text(0.03, 0.005,
             hint if hint else
             'пробіл: пуск/пауза · \u2192/\u2190: крок · Home: початок',
             fontsize=8, color='0.35')


def draw_scenario_frame(fig, frame, meta, types, t):
    """Кадр динамічного сценарію.

    Зліва – черга надходжень: нові завдання з'являються там на кадрі
    надходження; на кадрі плану вони «перелітають» у VM (стрілки).
    Права панель – раціонале останнього перепланування: для найбільшого
    нового завдання – час завершення при розміщенні в кінець черги
    кожної VM (обраний варіант – зелений).
    """
    fig.clear()
    s = meta['s']
    m = meta['m']
    tcur = frame['t']
    committed = frame['committed']
    moved = frame['moved']
    queued = frame['queued']     # [(task, y)]
    arrows = frame['arrows']     # {task: y}
    panel = frame['panel']
    p = meta['p']
    if frame['cmax'] is not None:
        final_end = frame['cmax']
    elif committed:
        final_end = max(en for (_, _, en) in committed.values())
    else:
        final_end = 1.0
    xmax = max(final_end * 1.06, 1.0)

    ax_b = fig.add_axes([0.05, 0.06, 0.53, 0.80])
    ax_p = fig.add_axes([0.62, 0.10, 0.35, 0.68])

    # ================= черга надходжень + колонки-VM =================
    total_w = m * (COL_W + COL_GAP) - COL_GAP
    q0 = -(COL_W + COL_GAP)

    def chip(axis, x0, y, dur, i, height=None, **kw):
        edge = kw.pop('edgecolor', '0.35')
        lw = kw.pop('lw', 0.6)
        dim = kw.get('alpha', 1) < 0.5
        h = dur if height is None else height
        axis.add_patch(Rectangle((x0 + 0.07, y), COL_W - 0.14, h,
                                  facecolor=TYPE_COLOR[types[i]],
                                  edgecolor=edge, lw=lw, **kw))
        if height is None:
            chip_label(axis, x0 + COL_W / 2, y, dur, i,
                       right_x=x0 + COL_W + 0.06, dim=dim)
        else:
            axis.text(x0 + COL_W / 2, y + h / 2, str(i), ha='center',
                      va='center', fontsize=6, color='white',
                      fontweight='bold')

    # черга
    ax_b.add_patch(Rectangle((q0, 0), COL_W, meta['queue_h'], fill=False,
                             lw=1.8, edgecolor='0.25'))
    ax_b.text(q0 + COL_W / 2, -xmax * 0.02, 'черга', ha='center',
              va='top', fontsize=9, color='0.25')
    for i, y in queued:
        chip(ax_b, q0, y, 0, i, height=QUEUE_CHIP_H, alpha=0.95)

    # привиди фішок у черзі (звідки полетіли) + стрілки
    for i, qy in arrows.items():
        ax_b.add_patch(Rectangle((q0 + 0.07, qy), COL_W - 0.14, QUEUE_CHIP_H,
                                 facecolor=TYPE_COLOR[types[i]], alpha=0.15,
                                 edgecolor='none'))
        j, st, en = committed[i]
        tx = j * (COL_W + COL_GAP) + COL_W / 2
        ax_b.annotate('', xy=(tx, (st + en) / 2),
                      xytext=(q0 + COL_W, qy + QUEUE_CHIP_H / 2),
                      arrowprops=dict(arrowstyle='->', color='0.2', lw=1.2))

    # колонки VM
    done = running = queued_n = 0
    for j in range(m):
        x0 = j * (COL_W + COL_GAP)
        ax_b.add_patch(Rectangle((x0, 0), COL_W, xmax, fill=False,
                                 lw=1.8, edgecolor='0.25'))
        ax_b.text(x0 + COL_W / 2, -xmax * 0.02, f'VM{j + 1}\ns={s[j]:g}',
                  ha='center', va='top', fontsize=9)
        for i, (jj, st, en) in committed.items():
            if jj != j:
                continue
            dur = en - st
            finished = tcur >= en
            active = (not finished) and tcur >= st
            if finished:
                done += 1
            elif active:
                running += 1
            else:
                queued_n += 1
            edge, lw = '0.35', 0.6
            if i in moved:
                edge, lw = 'red', 2.2
            elif active:
                edge, lw = 'black', 1.8
            chip(ax_b, x0, st, dur, i, alpha=0.35 if finished else 0.95,
                 edgecolor=edge, lw=lw)

    # моменти надходжень (без підписів)
    for tau, _cnt in meta['arrivals']:
        ax_b.axhline(tau, color='darkorange', ls='--', lw=1.3)

    ax_b.axhline(final_end, color='red', lw=1.4)
    ax_b.text(total_w + 0.18, final_end, 'Cmax', color='red',
              fontsize=9, va='center')
    ax_b.axhline(tcur, color='#08519c', lw=2)
    ax_b.text(total_w + 0.18, tcur, f't = {tcur:g}',
              color='#08519c', fontsize=9, va='center')
    ax_b.set_xlim(q0 - 0.25, total_w + 0.95)
    ax_b.set_ylim(xmax * 1.12, -xmax * 0.09)
    ax_b.set_xticks([])
    ax_b.set_ylabel('модельний час, с')
    handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c) for _, _, c in TASK_TYPES]
    handles.append(plt.Rectangle((0, 0), 1, 1, facecolor='white',
                                 edgecolor='red', lw=2))
    labels = [name for name, _, _ in TASK_TYPES] + ['переміщено при переплануванні']
    ax_b.legend(handles=handles, labels=labels, loc='lower right',
                fontsize=8, framealpha=0.9)
    ax_b.set_title('Оркестратор: черга надходжень, виконання, перепланування\n'
                   'пунктир – момент надходження; номер у фішці – id завдання',
                   fontsize=10)

    # ================= панель-раціонале =================
    if panel['kind'] == 'rationale':
        labels = [f'VM{j + 1}' for j, _, _ in panel['bars']]
        heights = [v for _, v, _ in panel['bars']]
        colors = ['green' if ch else '#9ecae1' for _, _, ch in panel['bars']]
        ax_p.bar(labels, heights, color=colors, edgecolor='0.3', lw=0.6)
        ax_p.axhline(panel['cmax_new'], color='red', lw=1.2,
                     label='планове завершення (Cmax)')
        c_old = panel['cmax_old']
        if c_old is not None:
            ax_p.axhline(c_old, color='0.5', ls='--', lw=1.1,
                          label='Cmax до перепланування')
        ax_p.set_ylabel('час завершення завдання, с')
        star, chosen = panel['task'], next(j for j, _, ch in panel['bars'] if ch)
        head = (f'чому завдання #{star} опинилося на VM{chosen + 1}:\n'
                'час завершення в кінці черги кожної VM\n'
                f'(green – обраний планом)')
        if c_old is not None:
            head += f'\nперепланування: Cmax {c_old:g} \u2192 {panel["cmax_new"]:g}'
        else:
            head += f'\nпочатковий план: Cmax = {panel["cmax_new"]:g}'
        ax_p.set_title(head, fontsize=9)
        ax_p.legend(fontsize=7, loc='lower right')
        ax_p.set_ylim(0, max(heights) * 1.25)
    else:
        ax_p.axis('off')
        ax_p.text(0.5, 0.5, 'завдання надходять у черзі\nліворуч; планувальник '
                  'розподілить їх\nна наступному кадрі',
                  ha='center', va='center', fontsize=11,
                  transform=ax_p.transAxes)

    fig.suptitle(f'Динамічний сценарій   t = {tcur:g} с', fontsize=12, y=0.96)
    fig.text(0.05, 0.005,
             'пробіл: пуск/пауза · \u2192/\u2190: крок · \u2191/\u2193: швидкість · Home: початок · '
             'Z: ітерації tabu search цього перепланування',
             fontsize=8, color='0.35')
