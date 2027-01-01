/* Two linked readers for the COIN N=20 release and CAPIVARA's measured iFUN spectra.
   The URL holds view state only. A measurement always comes from a field + label ID. */
(() => {
'use strict';
const $ = id => document.getElementById(id);
const survey = document.body.dataset.page, sag = survey === 'sagui';
const version = '?v=20270101-4';
const url = file => 'assets/galaxies/' + file + version;
const source = new URLSearchParams(location.search);
const teal = '#15546a', rust = '#a1431b', ink = '#132333';
const palette = sag ? ['#0a1026','#0e183a','#132050','#172867','#1e3777','#264885','#2c5994','#386d9c','#4384a0','#4b9ba4','#68b0ac','#94c2bb','#bdd4c9','#dcdec8','#e6d5a7','#edcd86','#edc166','#d6a351','#bf863d','#a96a2a'] :
  ['#1E295B','#E3D75A','#4E74A6','#B58B2B','#68A69C','#C96442','#80538A','#44312A'];
const filters = {F090W:'#3F4EA1',F115W:'#315FB9',F150W:'#2577D9',F182M:'#1FA2D6',F200W:'#28B5B5',F210M:'#39BF75',F277W:'#90D94A',F335M:'#E4D642',F356W:'#F0C145',F410M:'#EE9A3A',F430M:'#E97832',F444W:'#D85A2A',F460M:'#C9432B',F480M:'#A9362D'};
const startKey = sag ? '8' : '8932-3701';
const fieldName = f => sag ? 'SAGUI-' + f.key.replaceAll('_',' / ') : f.key;
const nLabel = n => 'Region '+n;
const fmt = v => Number.isFinite(v) ? Number(v.toPrecision(4)).toString() : 'masked';
const defRegion = f => sag ? (f.key==='8'?8:f.regions.reduce((a,b)=>d3.max(a.flux)>d3.max(b.flux)?a:b).id) :
  (f.key==='8932-3701'?5:f.regions.filter(r=>r.complete>1950).sort((a,b)=>b.count-a.count)[0]?.id || 1);
const fields = new Map();
let field, id, compare, mode, showModel, zoom, enabled = false;
let request = 0, probeIndex = null, downloadURL, copyTimer;
function setOptions(node, entries, current) {
  node.replaceChildren(...entries.map(([value,label])=>new Option(label,value)));
  node.value = String(current);
}
function geometry(f) {
  const cells = f.rows.map(() => new Uint8Array(f.width));
  const shapes = f.regions.map(r => ({id:r.id, d:'', border:''}));
  let left=f.width, top=f.rows.length, right=0, bottom=0;
  f.rows.forEach((runs,y) => {
    for(let p=0;p<runs.length;p+=3) {
      const x=runs[p],n=runs[p+1],i=runs[p+2];
      cells[y].fill(i,x,x+n);
      left=Math.min(left,x); right=Math.max(right,x+n);
      top=Math.min(top,y); bottom=Math.max(bottom,y+1);
      shapes[i-1].d+='M'+x+' '+y+'h'+n+'v1h-'+n+'Z';
    }
  });
  // Trace only outer edges of each region, including holes and disconnected pieces.
  cells.forEach((row,y)=>row.forEach((i,x)=>{
    if(!i)return;
    const s=shapes[i-1];
    if(row[x-1]!==i) s.border+='M'+x+' '+y+'v1';
    if(row[x+1]!==i) s.border+='M'+(x+1)+' '+y+'v1';
    if(cells[y-1]?.[x]!==i) s.border+='M'+x+' '+y+'h1';
    if(cells[y+1]?.[x]!==i) s.border+='M'+x+' '+(y+1)+'h1';
  }));
  return {shapes,box:[left-1,top-1,right-left+2,bottom-top+2].join(' ')};
}
function paintMap(node,f,interactive) {
  const svg=d3.select(node).append('svg').attr('viewBox',f.geom.box);
  const tiles=svg.selectAll('path').data(f.geom.shapes,d=>d.id).join('path')
    .attr('class','tiles').attr('d',d=>d.d).attr('fill',d=>palette[d.id-1]);
  if(!interactive) {svg.attr('aria-hidden','true');return;}
  svg.attr('role','img').attr('aria-label',fieldName(f)+' segmentation. Use the region selector to explore each colour.');
  tiles.on('click',d=>changeRegion(d.id)).append('title').text(d=>nLabel(d.id)+' · '+f.regions[d.id-1].count+(sag?' pixels':' spaxels'));
}
function markMap() {
  const svg=d3.select('#map svg');
  svg.selectAll('.rim').remove();
  for(const k of [compare,id]) if(k) {
    const path=field.geom.shapes[k-1].border;
    for(const [color,weight] of [[ink,3.9],['#ffffff',2.05]]) {
      svg.append('path').attr('class','rim').attr('d',path).attr('stroke',color).attr('stroke-width',weight)
        .attr('stroke-dasharray',k===compare?'4,3':null);
    }
  }
  const desc = k => {
    const r=field.regions[k-1];
    const pixel=sag?'pixel':'spaxel';
    const size=r.count+' '+pixel+(r.count===1?'':'s');
    const coverage=sag?'':' · '+r.complete+'/2201 channels';
    return '<span><strong>'+nLabel(k)+'</strong> · '+size+coverage+(k===compare?' · dashed outline':'')+'</span>';
  };
  $('map-info').innerHTML=desc(id)+(compare?desc(compare):'');
}
function chartSeries(k) {
  const r=field.regions[k-1];
  const divisor=mode==='sum'?1:r.count;
  const data=sag?r:field.series[k-1];
  return data.flux.map((v,i)=>({i,x:sag?field.wave[i]:4800+i,
    y:v==null?null:v/divisor, e:v==null?null:data.err[i]/divisor,
    model:r.model ? r.model[i]/divisor : null, sigmaFit:r.fitError ? r.fitError[i]/divisor : null}));
}
function changeRegion(k) {
  if(!enabled||id===k)return;
  if(k===compare)compare=id;
  id=k;
  update();
}
function updateURL() {
  const params=new URLSearchParams({field:field.key,region:String(id)});
  if(compare) params.set('compare',compare);
  if(mode==='mean') params.set('unit',mode);
  if(!sag&&zoom!=='all')params.set('window',zoom);
  if(sag&&!showModel)params.set('fit','off');
  history.replaceState(null,'',location.pathname+'?'+params+location.hash);
}
function update() {
  if(!enabled)return;
  $('field').value=field.key;
  $('region').value=String(id);
  $('unit').value=mode;
  setOptions($('gl-compare'),[['0','None'],...field.regions.filter(r=>r.id!==id).map(r=>[r.id,nLabel(r.id)])],compare);
  if(sag) {
    $('model-label').hidden=!field.regions[id-1].model;
    $('model').checked=showModel;
  } else {
    for(const b of $('windows').children) {
      b.disabled=b.dataset.window==='ha' && 6564.61*(1+field.z)>7000;
      b.title=b.disabled?'Hα lies outside the recorded interval':'';
      b.setAttribute('aria-pressed',String(zoom===b.dataset.window));
    }
  }
  $('share').textContent='Copy view link';
  markMap();renderGraph();csv();updateURL();
}
async function selectField(key,initial=null) {
  const f=fields.get(key)||fields.get(startKey);
  const token=++request;
  $('field').value=f.key;
  $('gl-status').hidden=false;
  $('gl-status').textContent='Loading '+fieldName(f)+'…';
  $('workspace').setAttribute('aria-busy','true');
  if(!sag&&!f.series) {
    $('explore').classList.add('waiting');
    try {
      const payload=await d3.json(url(f.key+'.json'));
      if(payload.key!==f.key||payload.series.length!==8||payload.series.some((a,i)=>a.id!==i+1||a.flux.length!==2201))throw Error('Invalid record');
      f.series=payload.series;
    } catch(e) {
      if(token!==request)return;
      $('workspace').setAttribute('aria-busy','false');
      $('explore').classList.remove('waiting');
      if(field)$('field').value=field.key;
      failure(()=>selectField(key,initial));return;
    }
  }
  if(token!==request)return;
  field=f;
  const option=k=>initial?.get(k);
  id=f.regions.find(r=>r.id===Number(option('region')))?.id || defRegion(f);
  compare=f.regions.find(r=>r.id!==id&&r.id===Number(option('compare')))?.id||0;
  mode=option('unit')==='mean'?'mean':'sum';
  showModel=option('fit')!=='off';
  zoom=option('window')==='o3'?'o3':option('window')==='ha'&&6564.61*(1+f.z)<=7000?'ha':'all';
  probeIndex=null;
  $('gl-status').hidden=true;
  $('workspace').setAttribute('aria-busy','false');
  $('explore').hidden=false;
  $('explore').classList.remove('waiting');
  enabled=true;
  $('map-title').textContent=fieldName(f);
  $('meta').textContent=sag?f.bands.length+' filters':'z = '+f.z.toFixed(5);
  $('map').replaceChildren();
  paintMap($('map'),f,true);
  setOptions($('region'),f.regions.map(r=>[r.id,nLabel(r.id)]),id);
  d3.selectAll('#gallery button').attr('aria-pressed',d=>String(d.key===field.key));
  $('original').href=sag ?
    'https://github.com/COINtoolbox/crp8_segmentation/blob/9c4b884a2bc9759b68fa90cc813286b401184960/results/figures/paper_repro/figure_03_segmentation_panels/psfmatched_n20/png/sagui'+f.key+'.png' :
    'https://github.com/RafaelSdeSouza/capivara/blob/23c920d3066b18d01b0a0b067fec626d22d63cda/inst/atlas/objects/'+f.key+'.json';
  update();
}
function csv() {
  const r=chartSeries(id), c=compare?chartSeries(compare):null;
  const scale=mode==='sum'?'total':sag?'per_pixel':'per_spaxel';
  const unit=sag?'uJy':'1e-17_erg_s-1_cm-2_A-1';
  const head=['field',sag?'band':'observed_vacuum_A',...(sag?['centre_um']:[])];
  for(const i of [id,compare].filter(Boolean))head.push('region_'+i+'_'+scale+'_'+unit,'region_'+i+'_error_'+unit);
  const hasFit=sag&&showModel&&r[0].model!=null;
  if(hasFit)head.push('bagpipes_'+scale+'_uJy','fit_error_'+scale+'_uJy');
  const rows=r.map((v,i)=>[fieldName(field),...(sag?[field.bands[i],v.x]:[v.x]),v.y,v.e,...(c?[c[i].y,c[i].e]:[]),...(hasFit?[v.model,v.sigmaFit]:[])].join(','));
  if(downloadURL)URL.revokeObjectURL(downloadURL);
  downloadURL=URL.createObjectURL(new Blob([[head.join(','),...rows].join('\n')+'\n'],{type:'text/csv;charset=utf-8'}));
  $('download').href=downloadURL;
  $('download').download=survey+'-'+field.key+'-region-'+id+(compare?'-vs-'+compare:'')+'-'+scale+'.csv';
  $('download').textContent=sag?'Download CSV':'Download full spectra (CSV)';
}
function renderGraph() {
  if(!enabled)return;
  const node=$('graph'), w=node.clientWidth, h=node.clientHeight;
  if(!w||!h)return;
  const narrow=w<480;
  const left=narrow?43:54,right=w-(narrow?21:25),top=41,base=h-50;
  const points=chartSeries(id), comparison=compare?chartSeries(compare):null;
  const model=sag&&showModel&&points[0].model!==null;
  const reference=sag?null:{ha:6564.61*(1+field.z),o3:5008.24*(1+field.z)};
  const locationX=sag?null:reference[zoom];
  const bounds=sag?[.77,4.97]:zoom==='all'?[4800,7000]:
    [Math.max(4800,Math.floor(locationX-54)),Math.min(7000,Math.ceil(locationX+54))];
  const visible=d=>d.x>=bounds[0]&&d.x<=bounds[1];
  const data=points.filter(visible), other=comparison?.filter(visible);
  const arrays=[data,other].filter(Boolean);
  const values=[];
  arrays.forEach(a=>a.forEach(d=>{
    if(d.y!=null) values.push(d.y-d.e,d.y+d.e);
    if(model&&a===data)values.push(d.model);
  }));
  values.push(0);
  const x=d3.scaleLinear().domain(bounds).range([left,right]);
  const y=d3.scaleLinear().domain([Math.min(...values),Math.max(...values)||1]).nice(5).range([base,top]);
  const unit=sag?'µJy':'10⁻¹⁷ erg s⁻¹ cm⁻² Å⁻¹';
  const units=unit+(mode==='mean'?(sag?' / pixel':' / spaxel'):'');
  const svg=d3.select(node).selectAll('svg').data([1]).join('svg')
     .attr('viewBox',[0,0,w,h].join(' ')).attr('role','group').attr('aria-label',fieldName(field)+' · '+nLabel(id)+' · flux density in '+units);
  svg.selectAll('*').remove();
  function add(t,cls=''){return svg.append(t).attr('class',cls)}
  function label(t,a,b,align='start',cls='gl-label'){return add('text',cls).attr('x',a).attr('y',b).attr('text-anchor',align).text(t)}
  const horizontal='translate('+left+',0)';
  const guides=add('g','gl-grid').attr('transform',horizontal).call(d3.axisLeft(y).ticks(5).tickSize(left-right).tickFormat(''));
  guides.select('.domain').remove();
  const tickfmt=v=>Math.abs(v)<.01&&v!==0||Math.abs(v)>9999?d3.format('.0e')(v):String(+v.toPrecision(4));
  const yAxis=add('g','gl-axis').attr('transform',horizontal).call(d3.axisLeft(y).ticks(5).tickSize(0).tickPadding(7).tickFormat(tickfmt));
  yAxis.select('.domain').remove();
  const ax=d3.axisBottom(x).ticks(narrow?4:7).tickSize(5).tickPadding(6).tickSizeOuter(0);
  if(!sag)ax.tickFormat(d3.format('d'));
  add('g','gl-axis').attr('transform','translate(0,'+base+')').call(ax);
  label((!sag&&narrow?'':'Flux density · ')+units,0,16);
  label(sag?'Wavelength (µm)':'Observed wavelength (Å)',(left+right)/2,h-4,'middle');
  if(!sag) {
    for(const [key,t] of [['ha','Hα'],['o3','[O III]']]) {
      const xpos=x(reference[key]); if(xpos<left||xpos>right)continue;
      add('line').attr('x1',xpos).attr('x2',xpos).attr('y1',top-2).attr('y2',base)
        .attr('stroke',rust).attr('stroke-dasharray','3 4').attr('opacity',.6);
      label(t,xpos,top-7,'middle','line-id');
    }
  }
  const line=d3.line().defined(d=>d.y!=null).x(d=>x(d.x)).y(d=>y(d.y));
  const area=d3.area().defined(d=>d.y!=null).x(d=>x(d.x)).y0(d=>y(d.y-d.e)).y1(d=>y(d.y+d.e));
  function path(a,generator,color,width,fill='none',dash=null) {
    return add('path').datum(a).attr('d',generator).attr('fill',fill).attr('stroke',color)
      .attr('stroke-width',width).attr('stroke-dasharray',dash).attr('stroke-linejoin','round');
  }
  function draw(a,second) {
    const col=second?rust:teal;
    if(!sag)path(a,area,'none',0,col).attr('opacity',.2);
    path(a,line,col,sag?1.7:zoom==='all'?1.15:1.85,'none',second&&sag?'5 4':null);
    if(sag) {
      for(const d of a) {
        const l=x(d.x), b=y(d.y-d.e), t=y(d.y+d.e);
        add('path').attr('d','M'+(l-3)+' '+b+'h6m-3 0V'+t+'m-3 0h6').attr('stroke',second?rust:ink).attr('stroke-width',1.3).attr('fill','none');
        add('circle').attr('cx',l).attr('cy',y(d.y)).attr('r',narrow?4.05:5.4)
          .attr('stroke',second?rust:ink).attr('stroke-width',second?2:1.3).attr('fill',second?'white':filters[field.bands[d.i]]);
        if(model&&!second) {
          const yy=y(d.model);
          add('path').attr('d','M'+l+' '+(yy-5)+'l5 5 -5 5 -5 -5Z').attr('stroke',ink).attr('stroke-width',1.55).attr('fill','white');
        }
      }
    }
  }
  if(other)draw(other,true);
  draw(data,false);
  $('plot-info').textContent=(sag?'Filled points show the measured flux. Bars show sky errors. '+(model?'Open diamonds show the model. The fit includes a 6% systematic error. ':''):'The shaded band shows ±1σ. Gaps mark incomplete channels. ')+
    (other?(sag?'Open rust circles':'The rust line')+' show'+(sag?'':'s')+' region '+compare+'. ':'')+
    (sag?'Select a filter to read its value.':'Select a wavelength to read its value.');
  const focus=add('g','focus');
  const rule=focus.append('line').attr('stroke',ink).attr('stroke-width',1).attr('opacity',.46).attr('y1',top).attr('y2',base);
  const rings=arrays.map((_,i)=>focus.append('circle').attr('fill','none').attr('stroke',i?rust:teal).attr('stroke-width',1.7).attr('r',sag?8:5));
  const hit=add('rect','probe').attr('x',left).attr('y',top-6).attr('width',right-left).attr('height',base-top+10).attr('fill','transparent')
    .attr('tabindex',0).attr('role','slider').attr('aria-label',sag?'Filter. Use left and right arrows.':'Wavelength. Use left and right arrows.')
    .attr('aria-valuemin',0).attr('aria-valuemax',data.length-1);
  function inspect(index) {
    probeIndex=Math.max(0,Math.min(index,data.length-1));
    const d=data[probeIndex], px=x(d.x);
    rule.attr('x1',px).attr('x2',px);
    const display=[sag?field.bands[d.i]+' · '+d.x+' µm':d.x+' Å'];
    arrays.forEach((a,i)=>{
      const q=a[probeIndex];
      rings[i].attr('visibility',q.y===null?'hidden':'visible').attr('cx',px).attr('cy',q.y==null?0:y(q.y));
      display.push((other?'R'+(i?compare:id)+'  ':'')+fmt(q.y)+(q.y===null?'':' ± '+fmt(q.e))+(sag&&q.y!==null?' '+units:''));
    });
    if(model)display.push('Model '+fmt(d.model)+' '+units,'Fit residual '+d3.format('+.2f')((d.y-d.model)/d.sigmaFit)+'σ');
    $('readout').replaceChildren(...display.map(str=>{const s=document.createElement('span');s.textContent=str;return s}));
    hit.attr('aria-valuenow',probeIndex).attr('aria-valuetext',display.join(', '));
  }
  const xs=data.map(d=>d.x);
  function point(event) {
    const box=svg.node().getBoundingClientRect();
    const v=x.invert((event.clientX-box.left)*w/box.width);
    const i=d3.bisectLeft(xs,v);
    inspect(i===xs.length||i>0&&v-xs[i-1]<xs[i]-v?i-1:i);
  }
  hit.node().addEventListener('pointermove',e=>{if(e.pointerType!=='touch')point(e)});
  hit.node().addEventListener('pointerdown',point);
  hit.node().addEventListener('keydown',event=>{
    const key=event.key;
    const steps={ArrowLeft:-1,ArrowDown:-1,ArrowRight:1,ArrowUp:1,PageUp:10,PageDown:-10,Home:-data.length,End:data.length};
    if(Object.hasOwn(steps,key)){event.preventDefault();inspect(probeIndex+steps[key])}
  });
  if(data.every(d=>d.y==null))$('plot-info').textContent='No complete channels in this region over the selected interval. Choose a wider wavelength range or another region.';
  const peak=data.reduce((best,d,i)=>d.y!=null&&(data[best].y==null||d.y>data[best].y)?i:best,0);
  inspect(probeIndex!=null&&probeIndex<data.length?probeIndex:peak);
}
function figure2() {
  const object=$('paper-field'),column=object.selectedIndex;
  const part=$('paper-strip');part.replaceChildren();
  const src='assets/images/research/capivara-segmentation.png';
  $('panel-note').textContent=[
    'Trace the curved boundaries near the bright central pair.',
    'Compare the small bright patch above the centre in the two partitions.',
    'Follow the nested regions from the centre to the edge.',
    'Look at the band across the centre of 10224-6104.',
    'Look for the compact patch near the lower right of the footprint.'
  ][column];
  // Fixed pixel windows on the unmodified 1040 x 561 figure. No bin IDs inferred.
  const edges=[4,211,418,625,832,1036];
  for(const [title,y,h] of [['SDSS',1,192],['CAPIVARA',201,180],['Voronoi',385,176]]){
    const cell=d3.select(part).append('figure');
    const x=edges[column],w=edges[column+1]-x-3;
    cell.append('svg').attr('role','img').attr('aria-label',title+' panel for '+object.value)
      .attr('viewBox',[x,y-(193-h)/2,w,193].join(' ')).attr('preserveAspectRatio','xMidYMid slice')
      .append('image').attr('href',src).attr('width',1040).attr('height',561);
    cell.append('figcaption').text(title);
  }
}
function threshold(t,targets) {
  const d=targets.find(r=>r.target===t);
  $('target-img').src=url('snr_'+String(t).padStart(2,'0')+'.png');
  $('target-img').alt='SAGUI-10 at target S/N '+t+', with '+d.n+' regions';
  $('target-info').textContent=d.n+' regions · minimum S/N '+d.low.toFixed(2)+' · median '+d.median.toFixed(2);
  document.querySelectorAll('[data-target]').forEach(b=>b.setAttribute('aria-pressed',String(+b.dataset.target===t)));
}
function failure(retry) {
  const el=$('gl-status');
  el.hidden=false;el.textContent='The measurements could not load. ';
  const btn=document.createElement('button');btn.textContent='Try again';btn.onclick=retry;el.append(btn);
}
async function init() {
  let payload;
  try {payload=await d3.json(url(survey+'.json'))}
  catch(e){failure(init);return}
  for(const f of payload.fields){f.geom=geometry(f);fields.set(f.key,f)}
  const menu=payload.fields.map(f=>[f.key,fieldName(f)]);
  setOptions($('field'),menu,startKey);
  const thumbs=d3.select('#gallery').selectAll('button').data(payload.fields,d=>d.key).join('button')
    .attr('aria-label',f=>'Explore '+fieldName(f)).on('click',async f=>{
      await selectField(f.key);
      $('workspace').scrollIntoView({block:'start'});
      $('field').focus({preventScroll:true});
    });
  thumbs.each(function(f){paintMap(this,f,false);d3.select(this).append('span').text(fieldName(f))});
  document.querySelector('.gl-roster').hidden=false;
  $('field').onchange=e=>selectField(e.target.value);
  $('region').onchange=e=>changeRegion(+e.target.value);
  $('gl-compare').onchange=e=>{compare=+e.target.value;update()};
  $('unit').onchange=e=>{mode=e.target.value;update()};
  $('reset').onclick=()=>selectField(startKey);
  $('share').onclick=async ()=>{
    try{
      const u=new URL(location.href);u.hash='';
      await navigator.clipboard.writeText(u.href);
      $('share').textContent='Link copied';
      clearTimeout(copyTimer);copyTimer=setTimeout(()=>$('share').textContent='Copy view link',2400);
    }catch{window.prompt('Copy this view link',location.href.split('#')[0])}
  };
  if(sag){
    $('model').onchange=e=>{showModel=e.target.checked;update()};
    threshold(5,payload.targets);
    document.querySelectorAll('[data-target]').forEach(b=>b.onclick=()=>threshold(+b.dataset.target,payload.targets));
  }else{
    figure2();$('paper-field').onchange=figure2;
    for(const b of $('windows').children)b.onclick=()=>{zoom=b.dataset.window;probeIndex=null;update()};
  }
  await selectField(source.get('field'),source);
  if(window.ResizeObserver)new ResizeObserver(()=>renderGraph()).observe($('graph'));
  else window.addEventListener('resize',renderGraph);
}
if(window.d3)init();
else failure(()=>location.reload());
})();
