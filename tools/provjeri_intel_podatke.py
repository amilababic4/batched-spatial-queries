"""Provjeri sažete podatke aplikacije prema objavljenim VTune izvozima."""
import csv
from pathlib import Path

base = Path(__file__).resolve().parents[1] / 'docs' / 'odbrana'

def read(path, delimiter=','):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.reader(f, delimiter=delimiter))

for row in read(base / 'intel-paralelno-mikroarhitektura.csv')[1:]:
    n, elapsed, cpi, retiring, front, speculation, back, mux = row
    source = read(base / f'intel-vtune-summary-{n}.tsv', '\t')[1:]
    def metric(name):
        return float(next(r[2] for r in source if r[0] in ('0', '1') and r[1] == name))
    assert abs(metric('Elapsed Time') - float(elapsed)) < 1e-6
    assert abs(metric('CPI Rate') - float(cpi)) < 1e-6
    assert abs(metric('MUX Reliability') - float(mux)) < 1e-6
    start = next(i for i, r in enumerate(source) if r[:2] == ['1', 'Performance-core (P-core)'] and not r[2])
    end = next(i for i in range(start + 1, len(source)) if source[i][0] == '1')
    section = source[start+1:end]
    for name, expected in zip(('Retiring', 'Front-End Bound', 'Bad Speculation', 'Back-End Bound'),
                              (retiring, front, speculation, back)):
        actual = float(next(r[2] for r in section if r[:2] == ['2', name]))
        assert abs(actual - float(expected)) < 1e-8, (n, name)

summary = read(base / 'podaci-intel' / 'hotspots-summary.tsv', '\t')
with (base / 'intel-hotspots-funkcije.csv').open(encoding='utf-8-sig', newline='') as f:
    hotspots = list(csv.DictReader(f))
for row in hotspots:
    source = next(r for r in summary if len(r) >= 5 and r[1] == row['funkcija'] and r[2] == row['modul'])
    assert abs(float(source[3]) - float(row['cpu_self_s'])) < 1e-6
    assert abs(float(source[4]) - float(row['udio_cpu_pct'])) < 1e-6

with (base / 'intel-paralelno-opterecenje.csv').open(encoding='utf-8-sig', newline='') as f:
    for r in csv.DictReader(f):
        num = lambda field: float(r[field].replace(',', '.'))
        cpu, elapsed = num('cpu_s'), num('proteklo_s')
        assert abs(cpu / elapsed - num('prosjecno_logickih_procesora')) < 1e-8
        assert abs(100 * cpu / elapsed / 12 - num('udio_svih_logickih_posto')) < 1e-8

print('OK: Intel mikroarhitektura, Hotspots i opterećenje odgovaraju izvorima.')
