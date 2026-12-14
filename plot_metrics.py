"""Generate dependency-free SVG plots from measured CSV."""
import argparse, csv, sys, math, html
from pathlib import Path
parser = argparse.ArgumentParser(description="Generate benchmark SVG plots")
parser.add_argument("csv", nargs="?", default="results/benchmark.csv", help="Path to benchmark CSV")
args = parser.parse_args()
p=Path(args.csv); rows=list(csv.DictReader(p.open()))
def chart(name,xlabel,ylabel,series):
    points=[pt for _,pts in series for pt in pts]
    if not points: return
    xmin,xmax=min(x for x,y in points),max(x for x,y in points); ymax=max(y for x,y in points) or 1
    def sx(x): return 80+560*(x-xmin)/(xmax-xmin or 1)
    def sy(y): return 330-260*y/ymax
    s=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 740 400"><rect width="740" height="400" fill="white"/><g font-family="Arial" font-size="12" fill="#16243a">',f'<text x="370" y="24" text-anchor="middle" font-size="20">{name}</text>','<path d="M80 55 V330 H650" fill="none" stroke="#333"/>']
    for i in range(5):
        y=ymax*i/4; s.append(f'<text x="70" y="{sy(y)+4}" text-anchor="end">{y:.3g}</text><path d="M80 {sy(y)} H650" stroke="#ddd"/>')
    for x in sorted({x for x,y in points}): s.append(f'<text x="{sx(x)}" y="348" text-anchor="middle">{x:g}</text>')
    for j,(label,pts) in enumerate(series):
        color=['#2563eb','#e87921','#159447','#8645ba'][j%4]; pts=sorted(pts)
        s.append(f'<polyline points="'+ ' '.join(f'{sx(x)},{sy(y)}' for x,y in pts)+f'" fill="none" stroke="{color}" stroke-width="2"/>')
        for x,y in pts: s.append(f'<circle cx="{sx(x)}" cy="{sy(y)}" r="4" fill="{color}"/>')
        s.append(f'<text x="{85+j*160}" y="48" fill="{color}">{html.escape(label)}</text>')
    s.append(f'<text x="370" y="380" text-anchor="middle">{xlabel}</text><text x="15" y="200" transform="rotate(-90 15 200)" text-anchor="middle">{ylabel}</text></g></svg>')
    out=p.parent/(name.replace(' ','_')+'.svg'); out.write_text(''.join(s)); print(out)
serial=[r for r in rows if r['mode']=='serial']; chart('Estimation error','Samples (log10)','Absolute error',[(k,[(math.log10(int(r['samples'])),float(r[k])) for r in serial]) for k in ['pi_error','integral_error']])
mpi=[r for r in rows if r['mode']=='mpi']; ns=sorted({int(r['samples']) for r in mpi}); chart('MPI speedup','Processes','Speedup',[(str(n),[(int(r['processes']),float(r['speedup'])) for r in mpi if int(r['samples'])==n]) for n in ns])
