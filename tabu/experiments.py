# -*- coding: utf-8 -*-
"""Пакетний прогін конфігурацій tabu search (config.toml) з текстовим звітом.

--configs all            – усі конфігурації з файлу;
--configs a,b            – лише названі.
Для кожної конфігурації проганяється той самий динамічний сценарій
(спільний сид з data.py), звіт – по кожному переплануванні:
LPT-старт, рекорд tabu search, глибина рекорду, критерій доступу, фінал.
"""
import tomllib

from .data import DEFAULT_SEED, make_scenario, times_matrix
from .dynamic import run_scenario


def load_configs(path, names_arg):
    """Читає config.toml і повертає список словників обраних конфігурацій."""
    with open(path, 'rb') as f:
        data = tomllib.load(f)
    configs = data.get('config', [])
    if not configs:
        raise SystemExit(f'у {path} немає жодної таблиці [[config]]')
    known = [c.get('name') for c in configs]
    if names_arg.strip().lower() == 'all':
        return configs
    names = [n.strip() for n in names_arg.split(',') if n.strip()]
    unknown = [n for n in names if n not in known]
    if unknown:
        raise SystemExit('невідомі конфігурації: ' + ', '.join(unknown)
                         + '\nнаявні: ' + ', '.join(known))
    return [c for c in configs if c.get('name') in names]


def _wave_report(run):
    """Рядки звіту одного перепланування."""
    h = run['history']
    lpt = h[0]['cmax']
    best = min(e['best'] for e in h)
    rec_it = max(range(len(h)), key=lambda k: -h[k]['best'])
    asp = sum(1 for e in h if e['aspiration'])
    blocked = sum(e['blocked'] for e in h[1:]) / max(1, len(h) - 1)
    return lpt, best, rec_it, len(h) - 1, asp, blocked


def run_configs(names_arg, seed=None, config_path='config.toml'):
    """Проганяє обрані конфігурації та друкує текстовий звіт."""
    if seed is None:
        seed = DEFAULT_SEED
    configs = load_configs(config_path, names_arg)

    p, s, types, groups = make_scenario(seed=seed)
    t = times_matrix(p, s)
    print(f'сценарій: {len(p)} завдань, {len(groups)} хвилі надходжень, '
          f'{len(s)} VM, сид {seed}')

    compare = []   # (назва, фінал, сумарне покращення, серединна глибина рекорду)
    for cfg in configs:
        params = {k: v for k, v in cfg.items()
                  if k not in ('name', 'comment')}
        frames, meta, summary = run_scenario(
            p, s, t, types, groups,
            tenure=params.get('tenure'),
            use_swap=params.get('use_swap', True),
            patience=params.get('patience', 25),
            max_iter=params.get('max_iter', 200))

        pstr = (', '.join(f'{k}={v}' for k, v in params.items())
                if params else 'дефолтні параметри')
        print(f'\n=== {cfg["name"]}  ({pstr})')
        if cfg.get('comment'):
            print(f'    {cfg["comment"]}')

        tot_lpt = tot_gain = 0.0
        depths = []
        for r in meta['runs']:
            lpt, best, rec_it, n_it, asp, blocked = _wave_report(r)
            gain = lpt - best
            tot_lpt += lpt
            tot_gain += gain
            depths.append(rec_it)
            print(f'  t={r["tau"]:>3}: завдань {len(r["ids"]):>2}, '
                  f'tenure {r["tenure"]:>2}, LPT {lpt:g} \u2192 TS {best:g} '
                  f'({gain:+g} с), рекорд @ {rec_it} з {n_it} іт., '
                  f'доступів {asp}, заблокованих/іт. {blocked:.1f}')
        print(f'  фінальне завершення сценарію: t = {meta["final_end"]:g} с, '
              f'сумарне покращення проти LPT: {tot_gain:g} с '
              f'({tot_gain / tot_lpt * 100:.1f} % від сумарного Cmax LPT)')
        compare.append((cfg['name'], meta['final_end'], tot_gain,
                        sum(depths) / len(depths)))

    print('\nПорівняння конфігурацій')
    print(f'  {"конфігурація":20}{"фінал":>8}{"покращення":>12}'
          f'{"рекорд @":>10}')
    for name, fend, gain, depth in compare:
        print(f'  {name:20}{fend:>8g}{gain:>12g}'
              f'{depth:>10.1f}')
