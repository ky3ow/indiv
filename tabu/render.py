# -*- coding: utf-8 -*-
"""Рендер кадру ітерації: коробки-VM з фішками завдань, збіжність, кандидати ходу.

Одна функція draw_frame малює кадр за записом логу – її використовують
і покроковий режим, і експорт стоп-кадрів для звіту.
"""
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

VM_BOX_H = 1.0          # висота коробки VM
VM_GAP = 0.25           # вертикальний зазор між коробками
TASK_CMAP = plt.get_cmap('tab20')


def _boxes_axis(fig, rect):
    return fig.add_axes(rect)


def draw_frame(fig, log, idx, p, s, t, lb, xmax=None):
    """Малює кадр ітерації idx у.fig (фігура очищається)."""
    fig.clear()
    entry = log[idx]
    m = len(s)
    if xmax is None:
        xmax = max(e['cmax'] for e in log) * 1.02

    # ---- розклад слів: ширина = загальна 1, права колонка = 0.42 ----
    ax_b = fig.add_axes([0.03, 0.06, 0.55, 0.82])
    ax_c = fig.add_axes([0.63, 0.55, 0.34, 0.33])
    ax_k = fig.add_axes([0.63, 0.10, 0.34, 0.33])

    # ================= панель 1: коробки-VM =================
    x = entry['x']
    loads = entry['loads']
    moved = entry['move']
    if entry['kind'] == 'move':
        hi = {moved[0]}
    elif entry['kind'] == 'swap':
        hi = {moved[0], moved[1]}
    else:
        hi = set()
    for j in range(m):
        y0 = (m - 1 - j) * (VM_BOX_H + VM_GAP)
        ax_b.add_patch(Rectangle((0, y0), xmax, VM_BOX_H, fill=False,
                                 lw=1.8, edgecolor='0.25'))
        ax_b.text(-xmax * 0.015, y0 + VM_BOX_H / 2, f'VM{j + 1} (s={s[j]:g})',
                  ha='right', va='center', fontsize=10)
        start = 0.0
        for i in range(len(x)):
            if x[i] != j:
                continue
            dur = t[i][j]
            is_moved = i in hi
            ax_b.add_patch(Rectangle((start, y0 + 0.15), dur, VM_BOX_H - 0.3,
                                     facecolor=TASK_CMAP(i % 20),
                                     edgecolor='red' if is_moved else 'none',
                                     lw=2.2 if is_moved else 0,
                                     alpha=0.95))
            if is_moved and entry['kind'] == 'move':
                ax_b.annotate('', xy=(start + dur / 2, y0 + VM_BOX_H),
                              xytext=(start + dur / 2, y0 + VM_BOX_H + 0.45),
                              arrowprops=dict(arrowstyle='->', color='red', lw=1.6))
            start += dur
        ax_b.text(xmax * 1.01, y0 + VM_BOX_H / 2, f'L={loads[j]:.0f}',
                  ha='left', va='center', fontsize=9, color='0.2')

    ax_b.axvline(lb, color='green', ls='--', lw=1.4, label='LB')
    ax_b.axvline(entry['cmax'], color='red', lw=1.4, label='Cmax')
    ax_b.set_xlim(-xmax * 0.18, xmax * 1.12)
    ax_b.set_ylim(-0.3, m * (VM_BOX_H + VM_GAP) - VM_GAP + 0.3)
    ax_b.set_yticks([])
    ax_b.set_xlabel('час, умовні одиниці')
    ax_b.set_title(f'Розподіл завдань між VM (ітерація {idx})', fontsize=11)
    ax_b.legend(loc='lower right', fontsize=8, framealpha=0.9)

    # ================= панель 2: збіжність =================
    xs = [e['it'] for e in log[:idx + 1]]
    cur = [e['cmax'] for e in log[:idx + 1]]
    bst = [e['best'] for e in log[:idx + 1]]
    ax_c.plot(xs, cur, color='0.55', lw=1.2, label='поточний Cmax')
    ax_c.plot(xs, bst, color='green', lw=1.8, label='рекордний Cmax')
    ax_c.axhline(lb, color='green', ls='--', lw=1)
    ax_c.axvline(idx, color='red', lw=1, alpha=0.6)
    ax_c.set_xlim(0, max(1, len(log) - 1))
    ymax = max(e['cmax'] for e in log) * 1.05
    ax_c.set_ylim(lb * 0.97, ymax)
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
            note = f'хід: завдання #{i} VM{a + 1} \u2192 VM{b + 1}  (\u0394Cmax = {entry["delta"]:+.1f})'
        else:
            i, k, a, b = entry['move']
            note = (f'обмін: #{i} (VM{a + 1}) \u2194 #{k} (VM{b + 1})  '
                    f'(\u0394Cmax = {entry["delta"]:+.1f})')
        if entry['aspiration']:
            note += '\nспрацював критерій доступу'
        ax_k.set_title(note, fontsize=9)
        ax_k.legend(fontsize=7, loc='lower right')
        ax_k.set_ylim(lb * 0.98, max(heights) * 1.03)

    # ================= заголовок кадру =================
    it_best = max(range(idx + 1), key=lambda k: log[k]['best'])
    fig.suptitle(
        f'Ітерація {idx}/{len(log) - 1}    '
        f'поточний Cmax = {entry["cmax"]:.1f}    '
        f'рекорд = {entry["best"]:.1f}    '
        f'нижня межа LB = {lb:.1f}    '
        f'заблокованих ходів: {entry["blocked"]}',
        fontsize=11, y=0.97)
    fig.text(0.03, 0.005,
             'пробіл: пуск/пауза · \u2192/\u2190: крок · \u2191/\u2193: швидкість · Home: початок',
             fontsize=8, color='0.35')
