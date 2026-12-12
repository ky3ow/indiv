# -*- coding: utf-8 -*-
"""Покроковий режим у нативному вікні (Qt-бекенд).

Керування: пробіл – пуск/пауза (1 ітерація/с), → / ← – крок вперед/назад,
↑ / ↓ – швидкість автопрогресу, Home – початок.
"""
import matplotlib

matplotlib.use('QtAgg')  # нативне вікно через PySide6 (без системних пакунків)

import matplotlib.pyplot as plt

from .render import draw_frame


def run_step_mode(res, p, s, t, lb):
    log = res['history']
    xmax = max(e['cmax'] for e in log) * 1.02

    fig = plt.figure(figsize=(13.5, 7.2))
    state = {'idx': 0, 'playing': False, 'interval': 1000.0}

    def show():
        draw_frame(fig, log, state['idx'], p, s, t, lb, xmax=xmax)
        fig.canvas.draw_idle()

    def goto(new_idx):
        if 0 <= new_idx < len(log):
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
