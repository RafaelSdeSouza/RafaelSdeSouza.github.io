// Unit-area synthetic line profiles. The vertical scale is per 1000 km/s.
(() => {
  'use strict';
  const box = document.getElementById('spectral-plot');
  const slider = document.getElementById('separation');
  const distance = document.getElementById('distance');
  const status = document.getElementById('line-status');
  if (!window.d3) {
    status.textContent = 'The plot could not load. See the construction below for the two profiles.';
    slider.disabled = true;
    return;
  }
  const svg = d3.select(box).select('svg');
  const sigma = 100;
  const gaussian = (v, s) => 1000 * Math.exp(-0.5 * (v/s)**2) / (s * Math.sqrt(2 * Math.PI));
  const velocities = d3.range(-400, 401);
  const reference = velocities.map(v => [v, gaussian(v, sigma)]);
  const x = d3.scaleLinear().domain([-400, 400]);
  const y = d3.scaleLinear().domain([0, 7]);
  const line = d3.line().x(d => x(d[0])).y(d => y(d[1]));
  const area = d3.area().x(d => x(d[0])).y1(d => y(d[1]));
  const element = (name, cls) => svg.append(name).attr('class',cls);
  const grid = element('g','profile-grid');
  const areaPath = element('path','profile-fill');
  const mixturePath = element('path','profile-pair');
  const referencePath = element('path','profile-single');
  const horizontal = element('g','scale-label');
  const vertical = element('g','scale-label');
  const xlabel = element('text','profile-label').text('Velocity (km/s)');
  const ylabel = element('text','profile-label').text('Flux density (10⁻³ s/km)');
  const cursor = element('g','profile-probe').attr('visibility','hidden');
  const guide = cursor.append('path').attr('stroke','currentColor').attr('stroke-opacity',.45);
  const points = ['profile-pair','profile-single'].map(cls =>
    cursor.append('circle').attr('class',cls).attr('r',4.7).attr('fill','white'));
  const probeLabel = cursor.append('text').attr('class','probe-label');
  const probe = element('rect','probe-event').attr('fill','transparent').style('cursor','crosshair');
  let pair;
  function update() {
    const d = Number(slider.value);
    const half = d / 2;
    const s = Math.sqrt(sigma**2 - half**2);
    pair = v => (gaussian(v-half,s) + gaussian(v+half,s)) / 2;
    const mixture = velocities.map(v => [v, pair(v)]);
    areaPath.attr('d',area(mixture));
    mixturePath.attr('d',line(mixture));
    distance.textContent = d + ' km/s';
    slider.setAttribute('aria-valuetext',distance.textContent);
    // For the symmetric pair, the curvature at v=0 changes sign at half=s.
    status.textContent = (d === 0 ? 'The two profiles coincide.' :
      half > s ? 'Two peaks in the mixture.' : 'One peak in the mixture.') +
      ' Each component has a dispersion of ' + s.toFixed(1) + ' km/s. The combined dispersion stays at 100 km/s.';
    cursor.attr('visibility','hidden');
  }
  function layout() {
    const width = Math.max(216, Math.floor(box.clientWidth));
    const height = Math.round(Math.min(425, Math.max(270,width * .59)));
    const l = 46, r = width - 18, t = 32, b = height - 50;
    x.range([l,r]); y.range([b,t]);
    svg.attr('viewBox',[0,0,width,height].join(' '));
    grid.attr('transform','translate('+l+',0)').call(d3.axisLeft(y).ticks(7).tickSize(l-r).tickFormat(''));
    grid.select('.domain').remove();
    horizontal.attr('transform','translate(0,'+b+')').call(d3.axisBottom(x)
      .tickValues(d3.range(-400,401,width < 300 ? 400 : width < 540 ? 200 : 100)).tickSizeOuter(0).tickPadding(6));
    vertical.attr('transform','translate('+l+',0)').call(d3.axisLeft(y).ticks(7).tickSize(0).tickPadding(8));
    xlabel.attr('x',(l+r)/2).attr('y',height - 3);
    ylabel.attr('transform','translate(13,'+(t+b)/2+') rotate(-90)');
    area.y0(b);
    referencePath.datum(reference).attr('d',line);
    probeLabel.attr('x',(l+r)/2).attr('y',14);
    probe.attr('x',l).attr('width',r-l).attr('y',t).attr('height',b-t)
      .on('mousemove', function() {
        const v = Math.round(x.invert(d3.mouse(this)[0]));
        guide.attr('d','M'+x(v)+','+t+'V'+b);
        const p = pair(v), q = gaussian(v,sigma);
        [p,q].forEach((a,i) => points[i].attr('cx',x(v)).attr('cy',y(a)));
        probeLabel.text(v+' km/s   ·   '+p.toFixed(2)+'  /  '+q.toFixed(2));
        cursor.attr('visibility','visible');
      })
      .on('mouseleave',() => cursor.attr('visibility','hidden'));
    update();
  }
  slider.addEventListener('input',update);
  layout();
  if ('ResizeObserver' in window) new ResizeObserver(layout).observe(box);
  else window.addEventListener('resize',layout);
})();
