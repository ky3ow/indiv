# -*- coding: utf-8 -*-
"""Покроковий режим у нативному вікні (Qt-бекенд).

Два режими:
  пошук     – ітерація за ітерацією, як Tabu Search будує розклад;
  виконання – фінальний розклад відграється в модельному часі (клавіша E).

Керування: пробіл – пуск/пауза, → / ← – крок (у виконанні: ±30 с),
↑ / ↓ – швидкість автопрогресу, Home – початок, E – зміна режиму.
"""
import matplotlib

matplotlib.use('QtAgg')  # нативне вікно через PySide6 (без системних пакунків)

import matplotlib.pyplot as plt

from .render import draw_frame, draw_execution_frame, draw_scenario_frame

SIM_STEP = 30.0  # крок модельного часу в режимі виконання


def run_scenario_mode(frames, meta, types, t):
    """Покроковий показ динамічного сценарію оркестрації."""
    fig = plt.figure(figsize=(13.5, 7.2))
    state = {'idx': 0, 'playing': False, 'interval': 1000.0}

    def show():
        draw_scenario_frame(fig, frames[state['idx']], meta, types, t)
        fig.canvas.draw_idle()

    def goto(new_idx):
        if 0 <= new_idx < len(frames):
            state['idx'] = new_idx
            show()

    def on_key(event):
        k = event.key
        if k == ' ':
            state['playing'] = not state['playing']
        elif k == 'right':
            goto(state['idx'] + 1)
        elif k == 'left':
            goto(state['idx'] - 1)
        elif k == 'up':
            state['interval'] = max(100.0, state['interval'] / 2)
            timer.set_interval(int(state['interval']))
        elif k == 'down':
            state['interval'] = min(4000.0, state['interval'] * 2)
            timer.set_interval(int(state['interval']))
        elif k == 'home':
            goto(0)

    timer = fig.canvas.new_timer(interval=int(state['interval']))
    timer.add_callback(lambda: goto(state['idx'] + 1) if state['playing'] else None)
    timer.start()

    fig.canvas.mpl_connect('key_press_event', on_key)
    show()
    plt.show()


def run_step_mode(res, p, s, t, lb, types):
    log = res['history']
    xmax = max(e['cmax'] for e in log) * 1.02

    fig = plt.figure(figsize=(13.5, 7.2))
    state = {
        'idx': 0, 'playing': False, 'interval': 1000.0,
        'mode': 'search',   # 'search' | 'exec'
        'tcur': 0.0,
    }

    def show():
        if state['mode'] == 'search':
            draw_frame(fig, log, state['idx'], p, s, t, lb, types, xmax=xmax)
        else:
            draw_execution_frame(fig, res['x'], res['loads'], p, s, t, lb,
                                  types, state['tcur'], res['cmax'])
        fig.canvas.draw_idle()

    def goto(new_idx):
        if 0 <= new_idx < len(log):
            state['idx'] = new_idx
            show()

    def on_key(event):
        k = event.key
        if k == 'e':
            state['mode'] = 'exec' if state['mode'] == 'search' else 'search'
            state['tcur'] = 0.0
            state['playing'] = False
            show()
            return
        if state['mode'] == 'search':
            if k == ' ':
                state['playing'] = not state['playing']
            elif k == 'right':
                goto(state['idx'] + 1)
            elif k == 'left':
                goto(state['idx'] - 1)
            elif k == 'up':
                state['interval'] = max(100.0, state['interval'] / 2)
                timer.set_interval(int(state['interval']))
            elif k == 'down':
                state['interval'] = min(4000.0, state['interval'] * 2)
                timer.set_interval(int(state['interval']))
            elif k == 'home':
                goto(0)
        else:  # режим виконання
            if k == ' ':
                state['playing'] = not state['playing']
            elif k == 'right':
                state['tcur'] = min(res['cmax'], state['tcur'] + SIM_STEP)
                show()
            elif k == 'left':
                state['tcur'] = max(0.0, state['tcur'] - SIM_STEP)
                show()
            elif k == 'home':
                state['tcur'] = 0.0
                show()

    def on_tick():
        if not state['playing']:
            return
        if state['mode'] == 'search':
            goto(state['idx'] + 1)
        else:
            state['tcur'] = min(res['cmax'], state['tcur'] + SIM_STEP)
            show()
            if state['tcur'] >= res['cmax']:
                state['playing'] = False

    timer = fig.canvas.new_timer(interval=int(state['interval']))
    timer.add_callback(on_tick)
    timer.start()

    fig.canvas.mpl_connect('key_press_event', on_key)
    show()
    plt.show()
