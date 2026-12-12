# -*- coding: utf-8 -*-
"""Покроковий режим у нативному вікні (Qt-бекенд).

Динамічний сценарій оркестрації: надходження батчів у черзі, перепланування,
виконання в модельному часі; Z – зум у tabu search поточного перепланування
(спочатку покрокова побудова LPT, далі ітерації пошуку).

Керування: пробіл – пуск/пауза, → / ← – крок, ↑ / ↓ – швидкість автопрогресу,
Home – початок, Z – зум у перепланування і назад.
"""
import matplotlib

matplotlib.use('QtAgg')  # нативне вікно через PySide6 (без системних пакунків)

import matplotlib.pyplot as plt

from .render import draw_frame, draw_scenario_frame


def run_scenario_mode(frames, meta, types, t):
    """Покроковий показ динамічного сценарію.

    Z – зум у перепланування поточної хвилі: спочатку покрокова побудова
    стартового розкладу за LPT (по одному завданню), далі ітерації tabu.
    Z – назад до сценарію.
    [ / ] – у сценарії: до попереднього/наступного надходження завдань;
            у зумі: до початку/кінця побудови LPT (без переходу до tabu).
    """
    from .render import draw_lpt_frame

    fig = plt.figure(figsize=(13.5, 7.2))
    state = {'idx': 0, 'playing': False, 'interval': 1000.0,
             'mode': 'scenario', 'zpos': 0, 'zrun': 0, 'last_run': 0}
    arrivals = [i for i, f in enumerate(frames) if f['queued']]

    def zoom_layout(run):
        """(кількість кадрів LPT, кількість кадрів ітерацій) у зумі."""
        return len(run.get('lpt', [])) + 1, len(run['history'])

    def show():
        if state['mode'] == 'zoom':
            run = meta['runs'][state['zrun']]
            nlpt, nts = zoom_layout(run)
            xmax = max(e['cmax'] for e in run['history']) * 1.02
            hint = ('пробіл: пуск/пауза · \u2192/\u2190: крок · '
                    'B: до рекордного розв\u2019язку · '
                    '\u005d: кінець LPT · \u005b: початок LPT · Home: початок · '
                    'Z: назад до сценарію')
            if state['zpos'] < nlpt:
                k = state['zpos']
                step = run['lpt'][k - 1] if k > 0 else None
                draw_lpt_frame(fig, step, run['p'], meta['s'], run['t'],
                               run['lb'], run['types'], xmax=xmax,
                               ids=run['ids'], k=k, n=len(run['lpt']),
                               base=run['base'],
                               base_tasks=run.get('base_tasks'), hint=hint)
            else:
                draw_frame(fig, run['history'], state['zpos'] - nlpt,
                           run['p'], meta['s'], run['t'], run['lb'],
                           run['types'], xmax=xmax, ids=run['ids'],
                           base=run['base'],
                           base_tasks=run.get('base_tasks'), hint=hint)
        else:
            draw_scenario_frame(fig, frames[state['idx']], meta, types, t)
        fig.canvas.draw_idle()

    def goto(new_idx):
        if 0 <= new_idx < len(frames):
            state['idx'] = new_idx
            r = frames[new_idx].get('run')
            if r is not None:
                state['last_run'] = r
            show()

    def zgoto(d):
        run = meta['runs'][state['zrun']]
        nlpt, nts = zoom_layout(run)
        ni = state['zpos'] + d
        if 0 <= ni < nlpt + nts:
            state['zpos'] = ni
            show()

    def zgoto_record():
        """Стрибок до ітерації, де востаннє встановлено рекорд
        (поточний розв'язок там = застосований у сценарії план)."""
        run = meta['runs'][state['zrun']]
        hist = run['history']
        best_i = 0
        for i in range(1, len(hist)):
            if hist[i]['best'] < hist[i - 1]['best']:
                best_i = i
        state['zpos'] = len(run.get('lpt', [])) + 1 + best_i
        show()

    def on_key(event):
        k = event.key
        if k == 'z':
            if state['mode'] == 'scenario':
                state['mode'] = 'zoom'
                state['zrun'] = state['last_run']
                state['zpos'] = 0
                state['playing'] = False
            else:
                state['mode'] = 'scenario'
                state['playing'] = False
            show()
            return
        if state['mode'] == 'scenario':
            if k == ' ':
                state['playing'] = not state['playing']
            elif k == 'right':
                goto(state['idx'] + 1)
            elif k == 'left':
                goto(state['idx'] - 1)
            elif k == ']':          # до наступного надходження завдань
                nxt = next((i for i in arrivals if i > state['idx']), None)
                if nxt is not None:
                    state['playing'] = False
                    goto(nxt)
            elif k == '[':          # до попереднього надходження
                prv = next((i for i in reversed(arrivals)
                            if i < state['idx']), None)
                if prv is not None:
                    state['playing'] = False
                    goto(prv)
            elif k == 'up':
                state['interval'] = max(100.0, state['interval'] / 2)
                timer.set_interval(int(state['interval']))
            elif k == 'down':
                state['interval'] = min(4000.0, state['interval'] * 2)
                timer.set_interval(int(state['interval']))
            elif k == 'home':
                goto(0)
        else:
            if k == ' ':
                state['playing'] = not state['playing']
            elif k == 'right':
                zgoto(1)
            elif k == 'left':
                zgoto(-1)
            elif k == 'b':
                zgoto_record()
            elif k == ']':          # пропустити покрокову побудову LPT
                run = meta['runs'][state['zrun']]
                nlpt, _nts = zoom_layout(run)
                if state['zpos'] < nlpt - 1:
                    state['zpos'] = nlpt - 1
                    show()
            elif k == '[':          # назад: з tabu до кінця LPT, потім початок
                run = meta['runs'][state['zrun']]
                nlpt, _nts = zoom_layout(run)
                if state['zpos'] >= nlpt:
                    state['zpos'] = nlpt - 1
                elif state['zpos'] > 0:
                    state['zpos'] = 0
                else:
                    return
                show()
            elif k == 'home':
                state['zpos'] = 0
                show()

    def on_tick():
        if not state['playing']:
            return
        if state['mode'] == 'scenario':
            goto(state['idx'] + 1)
        else:
            zgoto(1)

    timer = fig.canvas.new_timer(interval=int(state['interval']))
    timer.add_callback(on_tick)
    timer.start()

    fig.canvas.mpl_connect('key_press_event', on_key)
    show()
    plt.show()
