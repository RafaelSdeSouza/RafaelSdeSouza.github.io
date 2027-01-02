/* Separate from the original atlas controls. All region IDs refer to the released maps. */
(() => {
'use strict';
const $ = id => document.getElementById(id);
if ($('vv-choices')) {
  const buttons = Array.from($('vv-choices').children);
  buttons.forEach(button => button.onclick = () => {
    for (const b of buttons) {
      b.setAttribute('aria-pressed', String(b === button));
      $(b.getAttribute('aria-controls')).hidden = b !== button;
    }
  });
  $('vv-choices').hidden = false;
  return;
}
if (!$('sed-body')) return;
const colors = ['#af441f','#176b83'], ink = '#203646', grey = '#dce3e5';
const unit = a => {
  const norm = Math.hypot(...a);
  if (!(norm > 0)) throw Error('Empty SED');
  return a.map(x => x/norm);
};
// Ward's increase in within-group squared error, treating each released region equally.
function hierarchy(field) {
  const pool = field.regions.map(r => ({ids:[r.id], centre:unit(r.flux)}));
  const nodes = [];
  while (pool.length > 1) {
    let i0, j0, best = Infinity;
    pool.forEach((a,i) => pool.slice(i+1).forEach((b,j) => {
      const m = a.ids.length, n = b.ids.length;
      const cost = m*n/(m+n)*a.centre.reduce((s,x,k) => s+(x-b.centre[k])**2,0);
      if (cost < best) { best = cost; i0 = i; j0 = i+j+1; }
    }));
    const right = pool.splice(j0,1)[0], left = pool.splice(i0,1)[0];
    const ids = left.ids.concat(right.ids);
    const centre = left.centre.map((x,k) => (left.ids.length*x+right.ids.length*right.centre[k])/ids.length);
    const node = {left,right,ids,centre,step:pool.length+1};
    pool.push(node);
    nodes.push(node);
  }
  return nodes.reverse();
}
function branch(field,node,mode) {
  const regions = field.regions.filter(r => node.ids.includes(r.id));
  const pixels = d3.sum(regions,r => r.count);
  const sum = field.bands.map((_,i) => d3.sum(regions,r => r.flux[i]));
  const values = mode==='shape' ? unit(sum) : sum.map(n => n/(mode==='mean'?pixels:1));
  return {ids:node.ids.slice().sort((a,b)=>a-b),pixels,values};
}
const fieldSelect=$('sed-field'), splitSelect=$('sed-split'), mode=$('sed-mode');
let fields, field, nodes, current, treeRoot;
function tree() {
  treeRoot=d3.hierarchy(nodes[0],d=>d.left?[d.left,d.right]:null);
  d3.cluster().separation(()=>1).size([368,165])(treeRoot);
  // Equal depth steps keep all 19 selectable nodes distinct on small screens.
  const height=treeRoot.height;
  treeRoot.each(d => {d.y=10+161*(1-d.height/height);});
  $('sed-tree').replaceChildren();
  const svg=d3.select('#sed-tree').append('svg').attr('viewBox','0 -4 201 376')
    .attr('role','group').attr('aria-label','Regional SED hierarchy. Select a node or use the split menu.');
  svg.selectAll('path').data(treeRoot.links()).join('path').attr('fill','none')
    .attr('d',d=>'M'+d.source.y+','+d.source.x+'V'+d.target.x+'H'+d.target.y);
  svg.selectAll('text').data(treeRoot.leaves()).join('text').attr('x',179)
    .attr('y',d=>d.x+5).attr('font-size',15).text(d=>d.data.ids[0]);
  const controls=svg.selectAll('g').data(treeRoot.descendants().filter(d=>d.children).sort((a,b)=>a.data.step-b.data.step))
    .join('g').attr('transform',d=>'translate('+d.y+','+d.x+')').attr('role','button')
    .attr('tabindex',0).attr('aria-label',d=>'Split '+d.data.step)
    .on('click',d=>choose(d.data.step)).on('keydown',d=>{
      if (['Enter',' '].includes(d3.event.key)) { d3.event.preventDefault(); choose(d.data.step); }
    });
  controls.append('title').text(d=>'Split '+d.data.step);
  controls.append('circle').attr('r',11).attr('fill','transparent');
  controls.append('circle').attr('class','joint').attr('stroke',ink).attr('stroke-width',1.3);
}
function map() {
  const paths=new Map(field.regions.map(r=>[r.id,'']));
  let l=field.width,r=0,t=field.rows.length,b=0;
  field.rows.forEach((row,y)=>{
    for(let i=0;i<row.length;i+=3){
      const x=row[i],n=row[i+1],id=row[i+2];
      l=Math.min(l,x);r=Math.max(r,x+n);t=Math.min(t,y);b=Math.max(b,y+1);
      paths.set(id,paths.get(id)+'M'+x+' '+y+'h'+n+'v1h-'+n+'Z');
    }
  });
  $('sed-map').replaceChildren();
  const svg=d3.select('#sed-map').append('svg').attr('viewBox',[l-1,t-1,r-l+2,b-t+2].join(' '))
    .attr('role','img').attr('aria-label','SAGUI-'+field.key+' regional map. Grey regions lie outside the selected split.');
  svg.selectAll('path').data(field.regions).join('path').attr('d',d=>paths.get(d.id))
    .attr('shape-rendering','crispEdges').append('title').text(d=>'Region '+d.id+' · '+d.count+' pixels');
}
function chart(pair,units) {
  const el=$('sed-plot'), W=Math.max(el.clientWidth,260), H=Math.min(395,Math.max(W*.64,265));
  const left=68, bottom=H-48;
  el.replaceChildren();
  const svg=d3.select(el).append('svg').attr('viewBox',[0,0,W,H].join(' '))
    .attr('role','img').attr('aria-label','Observed SEDs of the two groups. Values by filter follow the figure.');
  const x=d3.scaleLinear().domain([.72,5.02]).range([left,W-13]);
  const y=d3.scaleLinear().domain([0,1.06*d3.max(pair,d=>d3.max(d.values))]).nice(5).range([bottom,31]);
  svg.append('g').attr('transform','translate(0,'+bottom+')').call(d3.axisBottom(x).tickValues([1,2,3,4,5]).tickSizeOuter(0));
  svg.append('g').attr('transform','translate('+left+',0)').call(d3.axisLeft(y).ticks(5,'~g').tickSizeOuter(0));
  svg.selectAll('g').attr('font-size',12).attr('font-family','inherit');
  svg.append('text').attr('x',(left+W-13)/2).attr('y',H-6).attr('text-anchor','middle').attr('font-size',14).text('Observed wavelength [µm]');
  svg.append('text').attr('x',left).attr('y',16).attr('font-size',14).text(units);
  const line=d3.line().x((d,i)=>x(field.wave[i])).y(y);
  pair.forEach(({values},k)=>{
    svg.append('path').attr('d',line(values)).attr('fill','none').attr('stroke',colors[k])
      .attr('stroke-width',2).attr('stroke-dasharray',k?'5,3':null);
    const marker=d3.symbol().type(k?d3.symbolSquare:d3.symbolCircle).size(W<380?28:42);
    svg.append('g').selectAll('path').data(values).join('path').attr('d',marker)
      .attr('transform',(d,i)=>'translate('+x(field.wave[i])+','+y(d)+')')
      .attr('fill',k?'white':colors[k]).attr('stroke',colors[k]).attr('stroke-width',1.7)
      .append('title').text((d,i)=>field.bands[i]+' · '+Number(d.toPrecision(5)));
  });
}
function choose(step) {
  splitSelect.value=String(step);
  current=nodes[step-1];
  const pair=[current.left,current.right].map(n=>branch(field,n,mode.value));
  const colour=(ids,fallback)=>colors[pair.findIndex(g=>ids.every(id=>g.ids.includes(id)))]||fallback;
  const svg=d3.select('#sed-tree');
  svg.selectAll('path').attr('stroke',d=>colour(d.target.data.ids,'#b4c1c7')).attr('stroke-width',1.8);
  svg.selectAll('text').attr('fill',d=>colour(d.data.ids,'#727e83'));
  svg.selectAll('g').attr('aria-pressed',d=>String(d.data===current)).select('.joint')
    .attr('r',d=>d.data===current?6:4.3).attr('fill',d=>d.data===current?ink:'white');
  d3.select('#sed-map').selectAll('path').attr('fill',d=>colour([d.id],grey));
  const units={mean:'Flux density [µJy per pixel]',sum:'Flux density [µJy]',shape:'Unit-length SED'}[mode.value];
  chart(pair,units);
  $('sed-summary').replaceChildren(...pair.map((g,k)=>{
    const span=document.createElement('span'); span.style.color=colors[k];
    span.textContent=(k?'□ Blue':'● Orange')+' · '+g.pixels.toLocaleString('en')+' pixels · Region'+(g.ids.length>1?'s ':' ')+g.ids.join(', ');
    return span;
  }));
  const table=document.createElement('table');
  table.createCaption().textContent=units;
  const header=table.createTHead().insertRow();
  for(const name of ['Filter','λ [µm]','Orange','Blue']){
    const th=document.createElement('th');th.scope='col';th.textContent=name;header.append(th);
  }
  const body=table.createTBody();
  field.bands.forEach((name,i)=>{
    const row=body.insertRow(), th=document.createElement('th');
    th.scope='row';th.textContent=name;row.append(th);
    for(const v of [field.wave[i],...pair.map(g=>g.values[i])])row.insertCell().textContent=Number(v.toPrecision(5));
  });
  $('sed-table').replaceChildren(table);
}
function select(key) {
  field=fields.find(f=>f.key===key)||fields[0];fieldSelect.value=field.key;
  nodes=hierarchy(field);
  splitSelect.replaceChildren(...nodes.map(n=>new Option('Split '+n.step,n.step)));
  tree();map();choose(1);
}
async function init() {
  try {
    fields=(await d3.json('assets/galaxies/sagui.json?v=20270101-4')).fields;
    fieldSelect.replaceChildren(...fields.map(f=>new Option('SAGUI-'+f.key.replaceAll('_',' / '),f.key)));
    fieldSelect.onchange=()=>select(fieldSelect.value);
    splitSelect.onchange=mode.onchange=()=>choose(+splitSelect.value);
    $('sed-reset').onclick=()=>{mode.value='mean';select('8');};
    $('sed-body').hidden=false;
    select(new URLSearchParams(location.search).get('field')||'8');
    $('sed-loading').hidden=true;
    let width=$("sed-plot").clientWidth;
    if(window.ResizeObserver)new ResizeObserver(()=>{
      const next=$("sed-plot").clientWidth;
      if(next!==width){width=next;requestAnimationFrame(()=>choose(current.step));}
    }).observe($("sed-plot"));
    else window.addEventListener('resize',()=>choose(current.step));
  } catch(error) {
    $('sed-body').hidden=true;
    $('sed-loading').hidden=false;
    $('sed-loading').textContent='The SEDs could not be loaded. ';
    const retry=document.createElement('button');retry.textContent='Try again';retry.onclick=init;
    $('sed-loading').append(retry);
  }
}
init();
})();
