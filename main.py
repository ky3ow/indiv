# -*- coding: utf-8 -*-
"""Демонстрація: тестовий пакет -> tabu search -> підсумок + візуалізація.

Приклади:
    .venv/bin/python main.py                     # підсумок у консоль
    .venv/bin/python main.py --gui               # покроковий GUI (сценарій)
    .venv/bin/python main.py --frames figs       # стоп-кадри для звіту
    .venv/bin/python main.py --configs all       # експерименти з config.toml
"""
import argparse


def main():
    ap = argparse.ArgumentParser(description='Tabu search: планування завдань на VM')
    ap.add_argument('--n-long', type=int, default=4, help='кількість завдань типу "відео"')
    ap.add_argument('--n-med', type=int, default=8, help='кількість завдань типу "звіти"')
    ap.add_argument('--n-short', type=int, default=12, help='кількість завдань типу "конвертація"')
    ap.add_argument('--m', type=int, default=6,
                    help='кількість VM у статичному пакеті (сценарій задається config.toml/data.py)')
    ap.add_argument('--seed', type=int, default=None,
                    help='сід генератора (за замовчуванням спільний DEFAULT_SEED з data.py)')
    ap.add_argument('--tenure', type=int, default=None, help='термін дії заборони (за замовчуванням (n+m)/2)')
    ap.add_argument('--iters', type=int, default=300, help='максимальна кількість ітерацій')
    ap.add_argument('--patience', type=int, default=25, help='зупинка після N ітерацій без покращення рекорду')
    ap.add_argument('--no-swap', action='store_true', help='вимкнути обміни (тільки move)')
    ap.add_argument('--gui', action='store_true',
                    help='покроковий GUI: динамічний сценарій у нативному вікні')
    ap.add_argument('--frames', metavar='DIR', help='каталог для стоп-кадрів (без GUI)')
    ap.add_argument('--configs', metavar='СПИСОК',
                    help='конфігурації з config.toml: "all" або назви через кому')
    args = ap.parse_args()

    from tabu.data import DEFAULT_SEED, make_problem, make_scenario, \
        lower_bound, times_matrix
    from tabu.solver import tabu_search

    seed = args.seed if args.seed is not None else DEFAULT_SEED

    if args.configs:
        from tabu.experiments import run_configs
        run_configs(args.configs, seed=seed)
        return

    p, s, types = make_problem((args.n_long, args.n_med, args.n_short),
                               args.m, seed)
    t = times_matrix(p, s)
    lb = lower_bound(p, s)
    res = tabu_search(p, s, t, tenure=args.tenure, max_iter=args.iters,
                      use_swap=not args.no_swap, patience=args.patience)
    hist = res['history']

    print(f'пакет: {len(p)} завдань ('
          + ', '.join(f'{types.count(nm)} \u201c{nm}\u201d'
                      for nm in dict.fromkeys(types))
          + f'), m={len(s)} VM (сид {seed})')
    print('тривалості p:', p)
    print(f'tenure = {res["tenure"]}, ітерацій виконано: {res["iters_run"]}')
    print(f'{"":20}{"LPT":>10}{"Tabu":>10}{"LB":>10}')
    print(f'{"Cmax":20}{res["lpt_cmax"]:10.1f}{res["cmax"]:10.1f}{lb:10.1f}')
    imp = (res["lpt_cmax"] - res["cmax"]) / res["lpt_cmax"] * 100
    gap = (res["cmax"] - lb) / lb * 100
    print(f'покращення проти LPT: {imp:.1f} %, відхилення від LB: {gap:.1f} %')

    best_it = max(range(len(hist)), key=lambda k: -hist[k]['best'])
    print(f'рекорд знайдено на ітерації {hist[best_it]["it"]}')

    lpt_loads = hist[0]['loads']
    spread = max(res['loads']) - min(res['loads'])
    print(f'розкид навантажень у фіналі: {spread:g}')
    print(f'\n{"VM":6}{"s_j":>6}{"LPT L_j":>10}{"Tabu L_j":>10}{"к-ть завдань":>14}')
    for j in range(len(s)):
        cnt = sum(1 for i in res['x'] if i == j)
        print(f'{j + 1:<6}{s[j]:>6g}{lpt_loads[j]:>10.1f}{res["loads"][j]:>10.1f}{cnt:>14d}')

    if args.frames:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        from tabu.render import draw_frame
        import os
        os.makedirs(args.frames, exist_ok=True)
        n_it = res['iters_run']
        marks = sorted({0, n_it // 4, n_it // 2, 3 * n_it // 4,
                        max(hist, key=lambda e: e['best'])['it'], n_it})
        xmax = max(e['cmax'] for e in hist) * 1.02
        for k in marks:
            fig = plt.figure(figsize=(13.5, 7.2))
            draw_frame(fig, hist, k, p, s, t, lb, types, xmax=xmax)
            out = f'{args.frames}/iter_{k:03d}.png'
            fig.savefig(out, dpi=130)
            plt.close(fig)
            print('записано', out)

    if args.gui:
        from tabu.dynamic import run_scenario
        from tabu.step import run_scenario_mode
        sp, ss, stypes, groups = make_scenario(seed=seed)
        st = times_matrix(sp, ss)
        frames, meta, summary = run_scenario(sp, ss, st, stypes, groups,
                                             tenure=args.tenure,
                                             max_iter=args.iters,
                                             patience=args.patience)
        print(f'сценарій: {len(sp)} завдань у {len(groups)} хвилях, '
              f'{len(frames)} кадрів, завершення t = {meta["final_end"]:g} с')
        for line in summary:
            print('  ' + line)
        run_scenario_mode(frames, meta, stypes, st)


if __name__ == '__main__':
    main()
