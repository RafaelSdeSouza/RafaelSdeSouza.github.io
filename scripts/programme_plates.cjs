/* Offline scientific plots for programme.html. Run with Node 22+ after
   prepare_paths.py. GZMERGER29, Fig. 5 of arXiv:2608.26326v1.
   The public explorer supplies the grid, support, centre labels, radii and
   binned medians. No re-fitting, clipping of the measured profiles or binning. */
'use strict';
const {writeFileSync} = require('node:fs');
const {deflateSync, crc32} = require('node:zlib');
const d3 = require('../assets/vendor/d3.v5.9.2.min.js');
const data = require('../assets/paths/gzmerger29.json');
const dir = __dirname + '/../assets/programme/';
const n = data.size;
const ink = ['#73e5e9','#ffb071'];
const save = (name,buf) => writeFileSync(dir+'gds4608-'+name,buf);
const flip = i => (n-1-Math.floor(i/n))*n + i%n;

// Intensity map, one sample per native pixel. Only the display stretch is
// nonlinear. The coordinate and profile calculations use the original values.
const ramp = d3.scaleLinear().domain([0,.09,.23,.36,.46,.62,.77,.9,1])
  .range(['#090f15','#0b1524','#193354','#355b81','#688ca0','#ce8a6e','#faad68','#ffda93','#fffbe6']);
const u32 = x => {const b=Buffer.alloc(4);b.writeUInt32BE(x);return b};
function chunk(type,block) {
  const packet = Buffer.concat([Buffer.from(type),block]);
  return Buffer.concat([u32(block.length),packet,u32(crc32(packet))]);
}
function plate(){
  const raw = Buffer.alloc((3*n+1)*n);
  data.image.forEach((v,i)=>{
    const k=flip(i);
    const {r,g,b}=d3.rgb(ramp(Math.asinh(1700*Math.max(0,v))/Math.asinh(1700)));
    raw.set([r,g,b],1+3*k+Math.floor(k/n));
  });
  save('f277w.png',Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
    chunk('IHDR',Buffer.concat([u32(n),u32(n),Buffer.from([8,2,0,0,0])])),
    chunk('IDAT',deflateSync(raw)),chunk('IEND',Buffer.alloc(0))]));
}
const fmt = x => Number(x.toFixed(2));
const pair = ([x,y]) => fmt(x)+','+fmt(y);
const svg = (w,h,body) => '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+w+' '+h+'" width="'+w+'" height="'+h+'">'+body+'</svg>\n';
function contours(key){
  let body='';
  ink.forEach((colour,centre)=>{
    const grid=new Float64Array(n*n).fill(-1);
    data.position.forEach((index,i)=>{
      if(data.label[i]===centre)grid[flip(index)]=data[key].rho[i];
    });
    // D3 closes contours at a mask edge. Keep only crossings between
    // valid samples from this centre. This also removes the frame.
    const valid=([x,y])=>{
      if(x<.5||y<.5||x>n-.5||y>n-.5)return false;
      const idx=Math.floor(y-.5)*n+Math.floor(x-.5);
      return grid[idx]>=0 &&
        grid[Math.ceil(y-.5)*n+Math.ceil(x-.5)]>=0;
    };
    const levels=[.10,.20,.30,.40,.50,.60,.70,.80,.90];
    for(const c of d3.contours().size([n,n]).thresholds(levels)(grid)){
      let line='';
      for(const rings of c.coordinates)for(const ring of rings){
        let pen=false;
        for(const p of ring){
          if(!valid(p)){pen=false;continue}
          line+=(pen?' ':'M')+pair(p);
          pen=true;
        }
      }
      if(!line)throw Error("No contours");
      const heavy=c.value===.5;
      body+='<path d="'+line+'" fill="none" stroke="'+colour+'" stroke-width="'+(heavy?.94:.49)+'" stroke-opacity="'+(heavy?1:.71)+'"/>\n';
    }
  });
  save(key+'.svg',svg(n,n,body));
}
function chart(key){
  const x=d3.scaleLinear().range([45,371]);
  const y=d3.scaleLog().domain([.0001,1]).range([111,9]);
  let out='<g fill="#cedce2" font-size="11.5" font-family="Arial,sans-serif">';
  for(const v of [1,.1,.01,.001,.0001]){
    out+='<path stroke="#82929f" stroke-opacity=".31" d="M45 '+y(v)+'H371"/><text x="39" y="'+(y(v)+4)+'" text-anchor="end">'+v+'</text>';
  }
  for(const v of [0,.25,.5,.75,1]){
    out+='<text x="'+x(v)+'" y="130" text-anchor="middle">'+v+'</text>';
  }
  data[key].median.forEach((values,j)=>{
    if(values.length!==30||!values.every(v=>v>=.0001&&v<=1))throw Error('Check profile range');
    const p=values.map((v,i)=>[x((i+.5)/values.length),y(v)]);
    out+='<path d="M'+p.map(pair).join(' ')+'" fill="none" stroke="'+ink[j]+'" stroke-width="1.65"/>';
    p.forEach(([a,b])=>{
      out+='<path transform="translate('+pair([a,b])+')" fill="'+ink[j]+'" stroke="#0c1822" stroke-width=".7" d="'+(j?'M0 -3L3 0 0 3 -3 0Z':'M-2.4 0a2.4 2.4 0 1 0 4.8 0a2.4 2.4 0 1 0 -4.8 0')+'"/>';
    });
  });
  save('plot-'+key+'.svg',svg(380,136,out+'</g>'));
}
plate();
for(const key of ['D','X']){contours(key);chart(key)}

