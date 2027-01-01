"""Rejection ABC on a Gaussian location problem. The diagram uses no survey data."""
from pathlib import Path
from random import Random
r=Random(1103)
trials=[(r.uniform(-3,3),r.uniform(-3,3)) for _ in range(420)]
pairs=[(x,y,x+r.gauss(0,.32),y+r.gauss(0,.32)) for x,y in trials]
s=['<svg xmlns="http://www.w3.org/2000/svg" width="700" height="360" viewBox="0 0 700 360"><rect width="700" height="360" fill="#0b2232"/>']
for i,tol in enumerate([2.,.7]):
 cx=178+345*i
 s.append(f'<path d="M{cx-141} 155h282M{cx} 14v282" stroke="#426075" stroke-width="1"/>')
 for x,y,sx,sy in pairs:
  ok=(sx*sx+sy*sy)**.5<=tol
  fill="#ffb550" if ok else "#759eac"
  radius="3.2" if ok else "1.65"
  s.append(f'<circle cx="{cx+x*46:.2f}" cy="{155-y*46:.2f}" r="{radius}" fill="{fill}"/>')
 s.append(f'<text x="{cx}" y="333" fill="#eef4ef" font-size="22" font-family="sans-serif" text-anchor="middle">Tolerance {tol:.1f}</text>')
s.append('</svg>')
(Path(__file__).resolve().parents[1]/"assets/images/research/abc-tolerances.svg").write_text(''.join(s))

