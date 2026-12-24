"""One-year gate for a test career: py -3 health.py <dir with attrs csv> <slot> [year]
Fails on the two faults seen so far (role attributes draining, top ratings inflating). Thresholds come from the unpatched runs."""
import sys, glob, pandas as pd

def load(d, slot, year):
    return pd.read_csv(f'{d}/attrs-{slot}-{year}-01-01.csv', sep=';').drop_duplicates('id').set_index('id')

def check(d, slot, year=None):
    if year is None:
        year = max(int(f.split('-01-01')[0][-4:]) for f in glob.glob(f'{d}/attrs-{slot}-*-01-01.csv'))
    a, b = load(d, slot, 2026), load(d, slot, year)
    years = max(1, year - 2026)
    old = lambda x: x[x.age >= 22]
    out = []
    for col in ('Teamwork', 'Tactic'):   # unpatched: -0.2 in two years
        v = old(b)[col].mean() - old(a)[col].mean()
        out.append((f'{col} 22+ change {v:+.2f}', v > -1.0))
    n0, n1 = (a.stars >= 4.5).sum(), (b.stars >= 4.5).sum()
    out.append((f'players >=4.5 stars {n0} -> {n1}', n1 <= n0 + 3 * years))
    j = a[(a.age < 21) & (a.stars >= 2.5)].join(b[['stars']], rsuffix='_b', how='inner')
    v = (j.stars_b - j.stars).mean()
    out.append((f'under-21 star change {v:+.2f}', -0.15 < v < 0.20 + 0.10 * years))
    return year, out

if __name__ == '__main__':
    year, out = check(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else None)
    print(f'{sys.argv[1]} slot {sys.argv[2]} at {year}')
    for text, ok in out:
        print(('  ok    ' if ok else '  FAIL  ') + text)
    sys.exit(0 if all(ok for _, ok in out) else 1)
