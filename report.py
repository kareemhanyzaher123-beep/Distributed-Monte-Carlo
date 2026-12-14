"""Generate a portable HTML report from measured benchmark CSV, no dependencies."""
import argparse, csv, html, sys
from pathlib import Path
parser = argparse.ArgumentParser(description="Generate benchmark HTML report")
parser.add_argument("csv", nargs="?", default="results/benchmark.csv", help="Path to benchmark CSV")
args = parser.parse_args()
src=Path(args.csv)
rows=list(csv.DictReader(src.open()))
if not rows: raise SystemExit('No measured data')
cols=['samples','mode','processes','seconds','speedup','efficiency','pi','integral','pi_error','integral_error','oracle','hosts']
parts=['<!doctype html><meta charset="utf-8"><title>Monte Carlo benchmark</title><style>body{font:16px system-ui;margin:32px;color:#172b4d;background:#f8fafc}table{border-collapse:collapse;background:white}td,th{border:1px solid #ddd;padding:8px;text-align:right}h2{margin-top:32px}.bar{background:#2563eb;height:18px;display:inline-block;vertical-align:middle;margin:4px 8px}small{color:#555}</style><h1>Distributed Monte Carlo</h1><p>Measured results only. Pi reference: 3.141592653589793. Integral of x² on [0,1]: 1/3.</p>']
if not any(r['mode']=='mpi' for r in rows): parts.append('<p><strong>Serial measurements only; MPI not verified.</strong></p>')
for n in sorted({int(r['samples']) for r in rows}):
    group=[r for r in rows if int(r['samples'])==n]; maximum=max(float(r['seconds']) for r in group)
    parts.append(f'<h2>Execution time — {n:,} samples</h2>')
    for r in group:
        parts.append(f'<div>{html.escape(r["mode"])} / {int(r["processes"])} process(es) <span class="bar" style="width:{float(r["seconds"])/maximum*65:.2f}%"></span>{float(r["seconds"]):.5f}s</div>')
parts.append('<h2>Measurements and validation</h2><table><tr>'+''.join(f'<th>{c}</th>' for c in cols)+'</tr>')
for r in rows:
    parts.append('<tr>'+''.join('<td>'+html.escape(f'{float(r[c]):.7g}' if c in ['seconds','speedup','efficiency','pi','integral','pi_error','integral_error'] else r[c])+'</td>' for c in cols)+'</tr>')
parts.append('</table><p><small>Efficiency is speedup divided by process count. Absolute estimation error is random and need not decrease monotonically.</small></p>')
out=src.with_suffix('.html'); out.write_text('\n'.join(parts),encoding='utf-8'); print(out)
