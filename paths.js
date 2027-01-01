/* RadialPaths: native JADES pixels and bin memberships from prepare_paths.py. */
(() => {
'use strict';
const $=id=>document.getElementById(id);
const fields=([['gzmerger09','GDS 2859'],['gzmerger29','GDS 4608']]);
const palette=['#006f74','#b84522'], light=['#6af6ed','#ffb07f'];
const fixed=(n,p=1)=>Number.isFinite(n)?n.toFixed(p).replace('-','−'):'—';
const sig=n=>n==null?'—':d3.format('.3~g')(n).replace('-','−');
const total=n=>n.toLocaleString('en-US');
const indexList=a=>d3.range(a.length);
const choose=(list,score)=>list.reduce((i,j)=>score(j)<score(i)?j:i);
if(!window.d3){$('gl-status').textContent='The interactive graphics could not load. Please reload or open the preprint.';return}
const plane=$('plane'), drawing=d3.select('#plane svg'), context=plane.querySelector('canvas').getContext('2d');
const url=new URLSearchParams(location.search);
let data,field,layer,key,index,channel;
let coords,lookup,side,left,top,base,pixels,limit,stats,revision=0,view,linkTimer;
const idAt=(x,y)=>lookup.get(y*1000+x);
const pos=i=>[coords[i][0]-left+.5,top-coords[i][1]+.5];
const proj=(i,dim)=>pos(i)[dim]*400/side;
const setStatus=msg=>{$('gl-status').textContent=msg;$('gl-status').hidden=!msg};
function gradient(colors,t){
  if(colors!==diverging)return d3.interpolateRgbBasis(colors)(t);
  const u=t*(colors.length-1),i=Math.min(colors.length-2,Math.floor(u));
  return d3.interpolateRgb(colors[i],colors[i+1])(u-i);
}
const thermal=['#060e1f','#122743','#285671','#6f989c','#e59463','#ffd899','#fff9e0'];
const diverging=['#173963','#255ead','#48a6c0','#f6f1de','#eb9d62','#c34d38','#731b34'];
const ocean=['#25245b','#244e8d','#048f97','#79c894','#f7dd76'];
const toColor=c=>{const {r,g,b}=d3.rgb(c);return [r,g,b,255]};
const stored=new Map();
function read(id){
  if(!stored.has(id))stored.set(id,d3.json('assets/paths/'+id+'.json?v=20270101-4')
    .catch(err=>{stored.delete(id);throw err}));
  return stored.get(id);
}
function initPositions(){
  coords=(data.position.map(k=>[k%data.size,Math.floor(k/data.size)]));
  lookup=new Map(coords.map(([x,y],i)=>[y*1000+x,i]));
  {
    side=field==='gzmerger09'?181:data.size;
    left=side===181?42:0;top=side===181?214:266;
  }
  context.canvas.width=context.canvas.height=side;
  drawing.attr('viewBox','0 0 400 400');
  $('map-title').textContent=fields.find(f=>f[0]===field)[1];
  $('meta').textContent=('F277W');
  plane.setAttribute('aria-label',('Select a JADES pixel'));
}
function defaultIndex(){
  {
    // A near-edge pixel whose two radii differ visibly.
    const ids=indexList(coords).filter(i=>data.label[i]===1);
    return choose(ids,i=>Math.abs(data.D.rho[i]-.77)+Math.abs(data.X.rho[i]-.39));
  }
}
function selectPosition(i,resetProbe=true){
  index=i;
  channel=data[key].bins[i];
}
function makeBase(){
  // One canvas cell per detector pixel. Rebuild the colour lookup only for a new layer.
  base=context.createImageData(side,side);
  pixels=coords.map((_,i)=>{const [x,y]=pos(i);return 4*(Math.floor(x)+side*Math.floor(y))});
  const scale=$('scale'),lut=colors=>d3.range(1025).map(i=>toColor(gradient(colors,i/1024)));
  const sample=(r,t)=>r[Math.min(1024,Math.max(0,Math.round(1024*t)))];
  function ramp(colors,a,b){
    scale.className='';
    scale.innerHTML=`<span>${a}</span><i class="ramp" style="background:linear-gradient(90deg,${colors.join(',')})"></i><span>${b}</span>`;
  }
  {
    const tones=lut(thermal),chart=lut(ocean);
    const intensity=n=>sample(tones,Math.asinh(Math.max(n,0)*1300)/Math.asinh(1300));
    for(let r=0;r<side;r++) for(let c=0;c<side;c++){
      const value=data.image[(top-r)*data.size+c+left];
      base.data.set(intensity(value),4*(r*side+c));
    }
    if(layer==='image')ramp(thermal,'Faint','Peak');
    if(layer==='rho')ramp(ocean,'0','1');
    if(layer==='label'){
      scale.className='plain';scale.innerHTML='<span>Centre A</span><span>Centre B</span>';
    }
    const centerColors=palette.map(toColor);
    coords.forEach(([x,y],i)=>{
      if(layer==='rho')base.data.set(sample(chart,data[key].rho[i]),pixels[i]);
      if(layer==='label')base.data.set(centerColors[data.label[i]],pixels[i]);
      if(layer==='image'&&[idAt(x-1,y),idAt(x+1,y),idAt(x,y-1),idAt(x,y+1)].includes(undefined))
        base.data.set([149,183,194,255],pixels[i]);
    });
  }
}
function markMap(){
  const mask=new ImageData(new Uint8ClampedArray(base.data),side,side);
  {
    const colors=light.map(toColor);
    data[key].bins.forEach((b,i)=>{if(channel===b)mask.data.set(colors[data.label[i]],pixels[i])});
  }
  context.putImageData(mask,0,0);
  drawing.selectAll('*').remove();
  const ring=(i,r,c)=>{
    for(const [width,stroke] of [[4.5,'#0d1626'],[2,c]])
      drawing.append('circle').attr('cx',proj(i,0)).attr('cy',proj(i,1)).attr('r',r)
        .attr('stroke',stroke).attr('stroke-width',width).attr('fill','none');
  };
  data.centres.forEach(([x,y],k)=>{
    const i=idAt(x,y);
    ring(i,6.8,light[k]);
    drawing.append('text').attr('x',proj(i,0)+(k? -12:12)).attr('y',proj(i,1)-10)
      .attr('font-size',16).attr('font-weight',600).attr('text-anchor',k?'end':'start')
      .attr('fill',light[k]).attr('stroke','#051120').attr('stroke-width',3)
      .attr('paint-order','stroke').text('AB'[k]);
  });
  ring(index,(10),'#fff');
  drawing.append('circle').attr('cx',proj(index,0)).attr('cy',proj(index,1))
    .attr('r',2).attr('stroke','#101822').attr('fill','#fff');
}

function buildChart(){
  const box=$('graph'), width=box.clientWidth,height=box.clientHeight;
  if(!width||!height)return;
  const margin={l:(57),r:14,t:34,b:51};
  const w=width-margin.l-margin.r,h=height-margin.t-margin.b;
  const x=d3.scaleLinear().domain(([0,1])).range([0,w]);
  const y=(d3.scaleSymlog().constant(.0002).domain([-.00018,1.12]).range([h,0]));
  const bins=(d3.range(30).map(i=>(i+.5)/30));
  const ticks=([0,.001,.01,.1,1]);
  const axisLabel=(key==='D'?'Local depth ρD':'Radial progression ρX');
  box.replaceChildren();
  const svg=d3.select(box).append('svg').attr('viewBox',`0 0 ${width} ${height}`)
    .attr('role','img').attr('aria-label',('Median relative F277W intensity for each centre by '+axisLabel));
  const body=svg.append('g').attr('transform',`translate(${margin.l},${margin.t})`);
  const label=(x,y,t,anchor)=>body.append('text').attr('x',x).attr('y',y).attr('text-anchor',anchor)
    .attr('class','gl-label').text(t);
  label(0,-15,('F277W intensity / peak'),'start');
  const caption=label(w/2,h+45,(axisLabel.slice(0,-1)),'middle');
  caption.append('tspan').attr('dy',3).attr('font-size',11).text(key);
  const vertical=d3.axisLeft(y).tickValues(ticks).tickFormat(v=>v).tickSize(0).tickPadding(7);
  body.append('g').attr('class','gl-grid').selectAll('line').data(ticks).join('line')
    .attr('x2',w).attr('y1',y).attr('y2',y);
  body.append('g').attr('class','gl-axis').call(vertical).select('.domain').remove();
  const xx=(x.ticks(w<285?4:6));
  body.append('g').attr('class','gl-axis').attr('transform',`translate(0,${h})`)
    .call(d3.axisBottom(x).tickValues(xx).tickSizeOuter(0).tickSize(4).tickPadding(6));
  const cursor=body.append('rect').attr('height',h).attr('width',w/((30))).attr('fill','#a1adba').attr('opacity',.22);
  const values=(data[key].median);
  if($('option').checked){
    {
      palette.forEach((c,k)=>{
        const area=d3.area().defined((b,i)=>values[k][i]!=null).x(x)
          .y0((b,i)=>y(data[key].p16[k][i])).y1((b,i)=>y(data[key].p84[k][i]));
        body.append('path').attr('d',area(bins)).attr('fill',c).attr('fill-opacity',.135);
      });
    }
  }
  const dots=[];
  palette.forEach((c,k)=>{
    const good=i=>values[k][i]!=null;
    const ids=indexList(bins);
    const line=d3.line().defined(good).x(i=>x(bins[i])).y(i=>y(values[k][i]));
    body.append('path').attr('d',line(ids)).attr('stroke',c).attr('stroke-width',(1.9))
      .attr('stroke-linejoin','round').attr('fill','none');
    const s=(w<350?2.3:3.35);
    const symbol=k?`M0,-${s*1.27}L${s*1.27},0L0,${s*1.27}L-${s*1.27},0Z`:
      d3.symbol().size(Math.PI*s*s)();
    dots.push(body.append('g').selectAll('path').data(ids.filter(good)).join('path')
      .attr('d',symbol).attr('fill',c).attr('stroke','#111b26').attr('stroke-width',(.83))
      .attr('vector-effect','non-scaling-stroke').attr('transform',i=>`translate(${x(bins[i])},${y(values[k][i])})`));
  });
  view=()=>{
    cursor.attr('x',x(bins[channel])-w/((60)));
    dots.forEach((selection,k)=>selection.attr('transform',i=>
      `translate(${x(bins[i])},${y(values[k][i])}) scale(${i===channel?1.58:1})`));
  };
  view();
  function probe(){
    const value=x.invert(d3.mouse(this)[0]);
    const j=choose(indexList(bins),i=>Math.abs(value-bins[i]));
    if(j!==channel)changeBin(j);
  }
  body.append('rect').attr('width',w).attr('height',h).attr('class','probe').attr('fill','transparent')
    .on('click',probe).on('mousemove',(null));
}
function mapDetails(){
  const box=$('map-info'),[x,y]=coords[index];
  {
    const a=data.label[index];
    box.innerHTML=`<strong>${field.toUpperCase()} · ${total(coords.length)} pixels</strong><br>
      <span>Pixel (${x}, ${y}) → ${ 'AB'[a] }</span><br>
      <span>ρ<sub>D</sub> ${fixed(data.D.rho[index],3)}</span><span>ρ<sub>X</sub> ${fixed(data.X.rho[index],3)}</span>
      <div class="numbers">d ${fixed(data.d[index])} · b ${fixed(data.b[index])} · R ${fixed(data.extent[a])} px</div>`;
    $('cue').textContent='Pick a pixel inside the outline or use the arrow keys. The highlighted pixels belong to the selected radial bin.';
  }
}
function describe(){
  $('probe').value=channel+1;
  $('channel').value=(channel+1)+((' / 30'));
  {
    const r=data[key],txt=[0,1].map(k=>`<span><strong>${'AB'[k]}</strong> ${sig(r.median[k][channel])} · ${total(r.count[k][channel])} px</span>`);
    $('readout').innerHTML=txt.join('');
    const omitted=!!r.median.some(m=>m[channel]==null);
    $('plot-info').textContent=`Bin ${fixed(channel/30,3)}–${fixed((channel+1)/30,3)}. ${omitted?'Fewer than six pixels give no median. ':''}Select a bin on the graph to trace it across both regions. The white ring stays on your chosen pixel.`;
  }
}
function download(){
  const rows=[];
  {
    rows.push(['system','coordinate','centre','bin','lower','upper','pixels','p16','median','p84']);
    for(const c of ['D','X'])for(const k of [0,1])for(let i=0;i<30;i++){
      const r=data[c];
      rows.push([field,'rho_'+c,'AB'[k],i+1,i/30,(i+1)/30,r.count[k][i],r.p16[k][i],r.median[k][i],r.p84[k][i]]);
    }
  }
  $('download').download=(field+'-profiles.csv');
  $('download').href='data:text/csv;charset=utf-8,'+encodeURIComponent(d3.csvFormatRows(rows));
}
function sync(){
  const [x,y]=coords[index],q=new URLSearchParams({field,x,y,layer,bin:channel+1});
  q.set('rho',key);
  if(!$('option').checked)q.set('marks','off');
  history.replaceState(null,'',location.pathname+'?'+q+location.hash);
  $('share').textContent='Copy view link';
}
function paint(){
  markMap();buildChart();mapDetails();describe();download();sync();
  d3.selectAll('[data-key]').attr('aria-pressed',function(){return this.dataset.key===key});
}
function changeBin(i){
  channel=i;view();describe();markMap();sync();
}
function pick(i){
  if(i==null)return;
  selectPosition(i);paint();
}
async function openField(id,params=new URLSearchParams()){
  const seq=++revision;
  const title=fields.find(f=>f[0]===id)||fields[(0)];
  $('field').value=title[0];
  setStatus('Loading '+title[1]+'…');
  $('workspace').setAttribute('aria-busy','true');
  $('explore').classList.add('waiting');
  try{
    const result=await read(title[0]);
    if(seq!==revision)return;
    data=result;field=title[0];
    layer=Array.from($('layer').options).some(o=>o.value===params.get('layer'))?params.get('layer'):$('layer').options[0].value;
    $('layer').value=layer;
    key=params.get('rho')==='X'?'X':'D';
    $('option').checked=params.get('marks')!=='off';

    initPositions();
    const x=Number(params.get('x')),y=Number(params.get('y'));
    const initial=Number.isInteger(x)&&Number.isInteger(y)&&x>=0&&x<=267&&y>=0&&y<=267?idAt(x,y):null;
    selectPosition(initial==null?defaultIndex():initial);
    const b=Number(params.get('bin'));
    if(Number.isInteger(b)&&b>=1&&b<=((30)))channel=b-1;
    $('explore').hidden=false;
    setStatus('');
    $('workspace').setAttribute('aria-busy','false');
    $('explore').classList.remove('waiting');
    makeBase();paint();
  }catch(err){
    if(seq!==revision)return;
    console.error(err);
    $('workspace').setAttribute('aria-busy','false');
    $('explore').hidden=true;
    setStatus('Could not load the measurements for '+title[1]+'.');
    const btn=document.createElement('button');
    btn.textContent='Try again';btn.onclick=()=>openField(id,params);
    $('gl-status').appendChild(btn);
  }
}
function start(){

  $('field').replaceChildren(...fields.map(([id,name])=>new Option((id.toUpperCase()),id)));
  $('field').onchange=e=>openField(e.target.value,new URLSearchParams({rho:key,layer}));
  $('layer').onchange=e=>{
    layer=e.target.value;

    makeBase();paint();
  };
  $('option').onchange=()=>{buildChart();sync()};
  $('reset').onclick=()=>openField(field);
  $('probe').oninput=e=>changeBin(Number(e.target.value)-1);
  plane.onclick=e=>{
    const rect=plane.getBoundingClientRect();
    const x=left+Math.floor((e.clientX-rect.left)*side/rect.width);
    const y=top-Math.floor((e.clientY-rect.top)*side/rect.height);
    pick(idAt(x,y));
  };
  plane.onkeydown=e=>{
    const delta={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,-1],ArrowUp:[0,1]}[e.key];
    if(!delta)return;
    e.preventDefault();
    const [x,y]=coords[index];
    for(let step=1;step<=side;step++){
      const i=idAt(x+delta[0]*step,y+delta[1]*step);
      if(i!=null){pick(i);break}
    }
  };
  {
    document.querySelectorAll('[data-key]').forEach(b=>b.onclick=()=>{
      key=b.dataset.key;selectPosition(index);makeBase();paint();
    });
  }
  $('share').onclick=async()=>{
    const href=location.href.split('#')[0];
    try{
      await navigator.clipboard.writeText(href);
      $('share').textContent='Link copied';
      clearTimeout(linkTimer);linkTimer=setTimeout(()=>$('share').textContent='Copy view link',2400);
    }catch(error){window.prompt('Copy this view link',href)}
  };
  new ResizeObserver(()=>{if(data&&!$('explore').hidden)buildChart()}).observe($('graph'));
  openField(url.get('field'),url);
}
start();
})();
