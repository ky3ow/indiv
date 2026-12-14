# -*- coding: utf-8 -*-
"""Пакетне виконання конфігурацій (config.toml) з текстовим звітом.

--configs all   – усі конфігурації з файлу;
--configs a,b    – лише названі (з чи без префікса configs.).

Формат config.toml: [presets.<назва>] і [configs.<назва>] (мапа, не масив).
Параметри конфігурації: configs.base -> пресети з include (по порядку) ->
власні ключі. Параметри даних (backlog, arrivals, wave, vm_speeds) і
tabu search (tenure, use_swap, patience, max_iter) описані у config.toml.
"""
import tomllib

from .data import DEFAULT_SEED, make_scenario, times_matrix
from .dynamic import run_scenario

DATA_KEYS = ('backlog', 'arrivals', 'wave', 'vm_speeds', 'seed')
TS_KEYS = ('tenure', 'use_swap', 'patience', 'max_iter', 'aspiration',
           'cand_k', 'use_tabu')
NON_PARAMS = ('include', 'comment')


def _merge(dst, src):
    for k, v in src.items():
        if k not in NON_PARAMS:
            dst[k] = v


def load_configs(path, names_arg):
    """Читає config.toml, розв'язує include; повертає мапу назва -> параметри."""
    with open(path, 'rb') as f:
        data = tomllib.load(f)
    presets = data.get('presets', {})
    configs = data.get('configs', {})
    if not configs or not isinstance(configs, dict):
        raise SystemExit(f'у {path} немає мапи [configs.<назва>]')
    if 'base' not in configs:
        raise SystemExit(f'у {path} немає [configs.base] – бази параметрів')

    resolved = {}

    def resolve(name, seen=()):
        if name in resolved:
            return resolved[name]
        if name in seen:
            raise SystemExit('цикл include: ' + ' -> '.join(seen + (name,)))
        cfg = configs[name]
        params = {} if name == 'base' else dict(resolve('base'))
        for inc in cfg.get('include', []):
            if inc in presets:
                _merge(params, presets[inc])
            elif inc in configs:
                _merge(params, resolve(inc, seen + (name,)))
            else:
                raise SystemExit(f'невідомий пресет/конфігурація: {inc}')
        _merge(params, cfg)
        resolved[name] = params
        return params

    for name in configs:
        resolve(name)

    unknown_keys = {k for params in resolved.values() for k in params
                    if k not in DATA_KEYS + TS_KEYS}
    if unknown_keys:
        raise SystemExit('невідомі параметри у config.toml: '
                         + ', '.join(sorted(unknown_keys)))

    if names_arg.strip().lower() == 'all':
        return resolved
    names = [n.strip().removeprefix('configs.') for n in names_arg.split(',')
             if n.strip()]
    unknown = [n for n in names if n not in resolved]
    if unknown:
        raise SystemExit('невідомі конфігурації: ' + ', '.join(unknown)
                         + '\nнаявні: ' + ', '.join(resolved))
    return {n: resolved[n] for n in names}


def _wave_report(run):
    """(LPT, рекорд, ітерація рекорду, ітерацій, доступів, заблокованих/іт.)"""
    h = run['history']
    lpt = h[0]['cmax']
    best = min(e['best'] for e in h)
    rec_it = max(range(len(h)), key=lambda k: -h[k]['best'])
    asp = sum(1 for e in h if e['aspiration'])
    blocked = sum(e['blocked'] for e in h[1:]) / max(1, len(h) - 1)
    return lpt, best, rec_it, len(h) - 1, asp, blocked


def run_configs(names_arg, seed=None, config_path='config.toml'):
    """Проганяє обрані конфігурації та друкує текстовий звіт.

    seed – сід з CLI (None, якщо не вказано). Пріоритет: явний --seed
    з CLI > seed у конфігурації > DEFAULT_SEED з data.py.
    """
    configs = load_configs(config_path, names_arg)

    compare = []   # (назва, VM, завдань, фінал, покращення, серединний рекорд)
    for name, params in configs.items():
        scenario = {k: params[k] for k in DATA_KEYS if k in params}
        cfg_seed = scenario.pop('seed', None)
        eff_seed = seed if seed is not None else (cfg_seed or DEFAULT_SEED)
        p, s, types, groups = make_scenario(seed=eff_seed, **scenario)
        t = times_matrix(p, s)
        n_backlog = len(groups[0][1])

        frames, meta, summary = run_scenario(
            p, s, t, types, groups,
            tenure=params.get('tenure'),
            use_swap=params.get('use_swap', True),
            patience=params.get('patience', 25),
            max_iter=params.get('max_iter', 200),
            aspiration=params.get('aspiration', True),
            cand_k=params.get('cand_k'), use_tabu=params.get('use_tabu', True))

        print(f'\n=== configs.{name}')
        if params.get('comment'):
            print(f'    {params["comment"]}')
        tsp = ', '.join(f'{k}={params[k]}' for k in TS_KEYS if k in params) \
            or 'tabu: дефолтні параметри'
        print(f'    дані: беклог {n_backlog}, хвилі +'
              + '/+'.join(str(len(ids)) for _, ids in groups[1:])
              + f' о t={", ".join(str(g[0]) for g in groups[1:])}; '
              f'{len(s)} VM (s={",".join(f"{x:g}" for x in s)}); '
              f'сід {eff_seed}; {tsp}')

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
        compare.append((name, len(s), len(p), meta['final_end'], tot_gain,
                        sum(depths) / len(depths)))

    print('\nПорівняння конфігурацій')
    print(f'  {"конфігурація":20}{"VM":>4}{"завдань":>9}{"фінал":>8}'
          f'{"покращення":>12}{"рекорд @":>10}')
    for name, m, n, fend, gain, depth in compare:
        print(f'  {name:20}{m:>4d}{n:>9d}{fend:>8g}{gain:>12g}'
              f'{depth:>10.1f}')
