/* SCONCE. Three independent point fields, in the same orthographic frame.
   The source arrays contain samples, not edges. Never join them in file order. */
(() => {
'use strict';
const $=id=>document.getElementById(id), qs=new URLSearchParams(location.search);
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const param=(k,v,a,b)=>qs.has(k)&&Number.isFinite(+qs.get(k))?clamp(+qs.get(k),a,b):v;
const fmt=n=>n.toLocaleString('en-US');
const rad=Math.PI/180;
const presets={paper:[40,10],xy:[-90,90],xz:[-90,0],yz:[0,0]};
let yaw=40,tilt=10,zoom=1,panX=0,panY=0,selection=-1,step=0;
let W,H,ratio,scale,centerX,centerY,X,Y,N,halo,field,method,renderer,distribution;
let playing=false,visible=true,frame=0,lastTime=0,queued=false,revision=0;
let space=$('space');
const repository='assets/sconce/';
const loaded=new Map();
function read(name){
  if(!loaded.has(name))loaded.set(name,fetch(repository+name+'.bin').then(r=>{
    if(!r.ok)throw new Error('Unavailable measurements');
    return r.arrayBuffer();
  }).catch(e=>{loaded.delete(name);throw e}));
  return loaded.get(name);
}
function coords(buffer,offset,len){
  const src=new Uint16Array(buffer,offset,len*3);
  const points=new Float32Array(len*3);
  for(let i=0;i<src.length;i++)points[i]=src[i]/800-2;
  return points;
}
function parse(b){
  const [n,m]=new Uint32Array(b,0,2);
  if(n+m!==206549||b.byteLength!==8+6*(n+m)+8*n)throw new Error('Incomplete fit');
  const p=8+6*(n+m);
  const obs=coords(b,8,n),real=coords(b,8+6*n,m);
  // Odd total number of triples. Align the 32-bit columns with their own buffers.
  const nearest=new Uint32Array(b.slice(p,p+4*n)),distance=new Float32Array(b.slice(p+4*n));
  const rank=Uint32Array.from({length:n},(_,i)=>i).sort((i,j)=>distance[j]-distance[i]);
  return {obs,real,nearest,distance,rank,sorted:distance.slice().sort(),n,m};
}
function dimensions(){
  W=space.clientWidth;H=space.clientHeight;
  if(!W||!H)return;
  ratio=Math.min(window.devicePixelRatio||1,1.8,Math.sqrt(1950000/(W*H)));
  space.width=Math.round(W*ratio);space.height=Math.round(H*ratio);
  $('wire').setAttribute('viewBox',`0 0 ${W} ${H}`);
}
function projection(){
  const a=yaw*rad,b=tilt*rad,sa=Math.sin(a),ca=Math.cos(a),sb=Math.sin(b),cb=Math.cos(b);
  X=[-sa,ca,0];Y=[-ca*sb,-sa*sb,cb];N=[ca*cb,sa*cb,sb];
  // Fit the full cube even when rotation puts a long diagonal upright.
  const vertical=75*(Math.abs(sb)*Math.SQRT2+Math.abs(cb));
  scale=Math.min((W-34)/108,(H-55)/Math.max(vertical,96))*zoom;
  centerX=W*.5+panX*W;centerY=H*.51+panY*H;
}
function screen(x,y,z){
  x-=37.5;y-=37.5;z-=37.5;
  return [centerX+scale*(X[0]*x+X[1]*y),centerY-scale*(Y[0]*x+Y[1]*y+Y[2]*z)];
}
const projected=(data,i)=>screen(data[3*i],data[3*i+1],data[3*i+2]);
function settings(){
  return {layers:[$('halo').checked,$('cos').checked,$('mock').checked],
    centre:$('section').checked?+$('slab-centre').value:37.5,
    half:$('section').checked?6.25:150,
    limit:$('outliers').checked?+$('threshold').value:-1};
}
// The GPU accumulates projected halo, cosmological and mock samples separately,
// then composites the three density channels without imposing a depth order.
function gpu(gl){
  function program(vs,fs){
    const p=gl.createProgram();
    for(const [stage,src] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
      const s=gl.createShader(stage);gl.shaderSource(s,src);gl.compileShader(s);
      if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
      gl.attachShader(p,s);gl.deleteShader(s);
    }
    gl.bindAttribLocation(p,0,'pos');gl.bindAttribLocation(p,1,'offset');
    gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error('Shader linking');
    return p;
  }
  const points=program(`
    attribute vec3 pos;
    attribute float offset;
    uniform vec3 xAxis, yAxis, eye;
    uniform vec4 view;
    uniform vec2 slab;
    uniform float size, limit;
    varying float strength;
    void main(){
      vec3 p=pos-37.5;
      vec2 q=vec2(dot(p,xAxis),dot(p,yAxis))*view.xy+view.zw;
      bool omit=abs(pos.z-slab.x)>slab.y || offset<=limit;
      gl_Position=vec4(q,omit?2.:0.,1.);
      gl_PointSize=size;
      strength=clamp(.8+dot(p,eye)*.005,.45,1.1);
    }`,`
    precision mediump float;
    varying float strength;
    uniform vec3 channel;
    void main(){
      vec2 uv=gl_PointCoord*2.-1.;
      float power=max(0.,1.-dot(uv,uv));
      gl_FragColor=vec4(channel*power*power*strength,1.);
    }`);
  const combine=program(`
    attribute vec2 pos;
    varying vec2 uv;
    void main(){uv=pos*.5+.5;gl_Position=vec4(pos,0.,1.);}`,`
    precision highp float;
    uniform sampler2D tex;
    uniform vec2 stepSize;
    varying vec2 uv;
    void main(){
      vec3 f=texture2D(tex,uv).rgb;
      vec3 b=(texture2D(tex,uv+stepSize*vec2(1.,1.)).rgb+
        texture2D(tex,uv+stepSize*vec2(-1.,1.)).rgb+
        texture2D(tex,uv+stepSize*vec2(1.,-1.)).rgb+
        texture2D(tex,uv-stepSize).rgb)*.25;
      vec3 sky=vec3(.024,.056,.098);
      vec3 c=sky+f.r*vec3(.63,.72,.9)+b.r*vec3(.13,.2,.32);
      float blue=min(1.,f.g*1.45),gold=min(1.,f.b*1.48);
      c=mix(c,vec3(.25,.82,1.),blue*.91);
      c=mix(c,vec3(1.,.62,.235),gold*.96);
      c+=vec3(.19,.19,.17)*min(blue,gold)+b.g*vec3(.035,.09,.15)+b.b*vec3(.16,.075,.02);
      gl_FragColor=vec4(c,1.);
    }`);
  const at=(p,k)=>gl.getUniformLocation(p,k),u=k=>at(points,k);
  function buffer(arr){
    const b=gl.createBuffer();gl.bindBuffer(gl.ARRAY_BUFFER,b);
    gl.bufferData(gl.ARRAY_BUFFER,arr,gl.STATIC_DRAW);return b;
  }
  const quad=buffer(new Float32Array([-1,-1,3,-1,-1,3]));
  const texture=gl.createTexture(),fb=gl.createFramebuffer();
  gl.bindTexture(gl.TEXTURE_2D,texture);
  for(const k of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,k,gl.LINEAR);
  for(const k of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,k,gl.CLAMP_TO_EDGE);
  gl.enableVertexAttribArray(0);
  gl.disable(gl.DEPTH_TEST);
  const attrib=(b,n,d)=>{gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.vertexAttribPointer(n,d,gl.FLOAT,false,0,0)};
  let width=0,height=0,uploaded,buf=[];
  return opts=>{
    if(field!==uploaded){
      buf.forEach(b=>gl.deleteBuffer(b));buf=[halo,field.real,field.obs,field.distance].map(buffer);uploaded=field;
    }
    gl.bindFramebuffer(gl.FRAMEBUFFER,fb);
    if(width!==space.width||height!==space.height){
      width=space.width;height=space.height;
      gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,width,height,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,texture,0);
      if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Render target');
    }
    gl.viewport(0,0,width,height);
    gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);
    gl.useProgram(points);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE);
    gl.uniform3fv(u('xAxis'),X);gl.uniform3fv(u('yAxis'),Y);gl.uniform3fv(u('eye'),N);
    gl.uniform4f(u('view'),2*scale/W,2*scale/H,2*centerX/W-1,1-2*centerY/H);
    gl.uniform2f(u('slab'),opts.centre,opts.half);
    gl.disableVertexAttribArray(1);gl.vertexAttrib1f(1,0);
    const q=clamp(Math.sqrt(scale/5),.80,1.36);
    for(let k=0;k<3;k++){
      if(!opts.layers[k])continue;
      attrib(buf[k],0,3);
      if(k===2){gl.enableVertexAttribArray(1);attrib(buf[3],1,1)}
      gl.uniform1f(u('limit'),k===2?opts.limit:-1);
      gl.uniform1f(u('size'),(k===0?2.45:k===1?4.55:3.5)*ratio*q);
      gl.uniform3f(u('channel'),k===0 ? .178*clamp(scale/5,.42,1) : 0,k===1 ? .14 : 0,k===2 ? .215 : 0);
      gl.drawArrays(gl.POINTS,0,[halo.length/3,field.m,field.n][k]);
    }
    gl.disableVertexAttribArray(1);gl.disable(gl.BLEND);
    gl.bindFramebuffer(gl.FRAMEBUFFER,null);gl.useProgram(combine);
    gl.uniform2f(at(combine,'stepSize'),2*ratio/width,2*ratio/height);
    attrib(quad,0,2);gl.drawArrays(gl.TRIANGLES,0,3);
  };
}

// CPU fallback keeps the camera, sample membership, selection and all measurements.
function software(){
  const ctx=space.getContext('2d',{alpha:false});
  let buf;
  return opts=>{
    const w=space.width,h=space.height;
    if(!buf||buf.width!==w||buf.height!==h)buf=ctx.createImageData(w,h);
    const a=buf.data;a.fill(0);
    const s=scale*ratio,cx=centerX*ratio,cy=centerY*ratio;
    for(let k=0;k<3;k++){
      if(!opts.layers[k])continue;
      const p=[halo,field.real,field.obs][k];
      const r=Math.max(1.1,[1.22,2.28,1.75][k]*ratio*clamp(Math.sqrt(scale/5),.8,1.36));
      const inv=1/(r*r),bright=[48*clamp(scale/5,.42,1),39,58][k];
      for(let j=0;j<p.length;j+=3){
        const zz=p[j+2];
        if(Math.abs(zz-opts.centre)>opts.half||(k===2&&field.distance[j/3]<=opts.limit))continue;
        const x=p[j]-37.5,y=p[j+1]-37.5,z=zz-37.5;
        const u=cx+s*(X[0]*x+X[1]*y),v=cy-s*(Y[0]*x+Y[1]*y+Y[2]*z);
        if(u<0||u>=w||v<0||v>=h)continue;
        const m=bright*(.8+.005*(N[0]*x+N[1]*y+N[2]*z));
        const l=Math.max(0,Math.ceil(u-r)),right=Math.min(w-1,Math.floor(u+r));
        for(let t=Math.max(0,Math.ceil(v-r));t<=Math.min(h-1,Math.floor(v+r));t++){
          const dy=1-(t-v)*(t-v)*inv;
          for(let q=l;q<=right;q++){
            const f=dy-(q-u)*(q-u)*inv;
            if(f>0)a[4*(t*w+q)+k]+=f*f*m;
          }
        }
      }
    }
    for(let j=0;j<a.length;j+=4){
      const b=Math.min(1,a[j+1]/175),g=Math.min(1,a[j+2]/172),t=1-.9*b;
      const m=1-.93*g,f=Math.min(b,g)*44;
      a[j+2]=((25+.97*a[j])*t+238*b)*m+60*g+f;
      a[j+1]=((14+.8*a[j])*t+195*b)*m+156*g+f;
      a[j]=((6+.7*a[j])*t+60*b)*m+249*g+f;
      a[j+3]=255;
    }
    ctx.putImageData(buf,0,0);
  };
}
function fallback(){
  const canvas=space.cloneNode(false);space.replaceWith(canvas);space=canvas;
  renderer=software();controls();dimensions();schedule();
}
function initRenderer(){
  try{
    const gl=space.getContext('webgl',{alpha:false,antialias:false,depth:false,powerPreference:'low-power'});
    if(!gl){renderer=software();return}
    renderer=gpu(gl);
    space.addEventListener('webglcontextlost',e=>{e.preventDefault();stop();fallback()},{once:true});
  }catch{fallback()}
}
const vertices=Array.from({length:8},(_,i)=>[i&1?75:0,i&2?75:0,i&4?75:0]);
function wireframe(opts){
  const wire=d3.select('#wire');
  wire.selectAll('*').remove();
  const vertices2=vertices.map(v=>screen(...v));
  const path=(d,color,width,opacity=1)=>wire.append('path').attr('d',d).attr('stroke',color)
    .attr('stroke-width',width).attr('opacity',opacity).attr('fill','none');
  const line=(a,b,c,w,o)=>path('M'+a+'L'+b,c,w,o);
  const label=(p,t,c='#c4d5e2')=>wire.append('text').attr('x',p[0]).attr('y',p[1]).attr('fill',c)
    .attr('font-family','var(--mono)').attr('font-size',13).text(t);
  let edges='';
  for(let i=0;i<8;i++)for(const k of [1,2,4])if(!(k&i))edges+='M'+vertices2[i]+'L'+vertices2[i+k];
  path(edges,'#a9c5e0',.85,.38);
  if(opts.half<75){
    for(const h of [opts.centre-opts.half,opts.centre+opts.half])
      path('M'+[0,1,3,2].map(i=>screen(vertices[i][0],vertices[i][1],h)).join('L')+'Z','#eaf3fc',1,.68);
  }
  const step=scale>12?5:10,sw=step*scale,base=H-22;
  path(`M20,${base-4}v4 h${sw}v-4`,'#d2e0eb',1.5);label([20,base-12],step+' Mpc/h');
  const mid=[W-49,H-42];
  'XYZ'.split('').forEach((t,k)=>{
    const u=X[k],v=-Y[k];
    if(u*u+v*v<.10)return;
    const p=[mid[0]+u*24,mid[1]+v*24];
    line(mid,p,'#aecbde',1.5);label([mid[0]+u*34-4,mid[1]+v*34+4],t);
  });
  if(selection>=0){
    const a=projected(field.obs,selection),b=projected(field.real,field.nearest[selection]);
    line(a,b,'#051422',4);line(a,b,'#ffffff',1.5);
    for(const [i,c] of [[1,'#7ce6ff'],[0,'#ffb568']]){
      const [x,y]=i?b:a;
      for(const [w,color] of [[4,'#08131f'],[1.8,c]])wire.append('circle').attr('cx',x).attr('cy',y)
        .attr('r',i?6:10).attr('fill','none').attr('stroke',color).attr('stroke-width',w);
    }
    const tag=$('tag');
    tag.hidden=a[0]<0||a[0]>W||a[1]<0||a[1]>H;
    tag.style.left=clamp(a[0]+14,6,W-147)+'px';tag.style.top=clamp(a[1]-35,6,H-36)+'px';
  }else $('tag').hidden=true;
}
function draw(){
  queued=false;
  if(!field||!W||!H||!visible)return;
  const opts=settings();
  projection();
  try{renderer(opts)}catch(e){console.error(e);fallback();return}
  wireframe(opts);
}
function schedule(){if(!queued){queued=true;requestAnimationFrame(draw)}}
function chart(){
  if(!field||!distribution)return;
  const box=$('cdf'),w=box.clientWidth,h=box.clientHeight;
  if(!w||!h)return;
  const width=w-52,height=h-36,threshold=+$('threshold').value;
  const x=d3.scaleSymlog().constant(.5).domain([0,20]).range([0,width]);
  const y=d3.scaleLinear().domain([0,1]).range([height,0]);
  const fraction=(a,t)=>d3.bisectRight(a,t)/a.length;
  const percent=fraction(field.sorted,threshold)*100;
  box.replaceChildren();
  const svg=d3.select(box).append('svg').attr('viewBox',`0 0 ${w} ${h}`)
    .attr('role','img').attr('aria-label','Fraction of all mock observed samples within the marked distance, from zero to 20 Mpc per h.');
  const g=svg.append('g').attr('transform','translate(39,11)');
  const tick=(x,y,t,anchor)=>g.append('text').attr('x',x).attr('y',y).attr('text-anchor',anchor)
    .attr('font-size',13).attr('font-family','var(--sans)').attr('fill','#b7cada').text(t);
  [0,.5,1].forEach(f=>{
    g.append('line').attr('x2',width).attr('y1',y(f)).attr('y2',y(f)).attr('stroke','#415465');
    tick(-7,y(f)+4,f*100+'%','end');
  });
  for(const v of [0,1,5,20])tick(x(v),height+19,v,'middle');
  const drawLine=(arr,color,thickness,dash)=>{
    const curve=d3.line().x(i=>i).y(i=>y(fraction(arr,x.invert(i))));
    g.append('path').attr('d',curve(d3.range(width+1))).attr('stroke',color)
     .attr('stroke-width',thickness).attr('fill','none').attr('stroke-dasharray',dash);
  };
  drawLine(distribution,'#afbed5',1.5,'4 3');
  drawLine(field.sorted,'#ffb568',2.4,null);
  g.append('line').attr('x1',x(threshold)).attr('x2',x(threshold)).attr('y2',height).attr('stroke','#c0cfde');
  g.append('circle').attr('cx',x(threshold)).attr('cy',y(percent/100)).attr('r',4.6)
    .attr('fill','#ffb568').attr('stroke','#0b111b').attr('stroke-width',1.4);
  svg.on('click',function(){
    $('threshold').value=x.invert(clamp(d3.mouse(this)[0]-39,0,width));
    thresholdChanged();
  });
  $('distance').textContent=threshold.toFixed(2)+' Mpc/h';
  const k=method==='sconce'?'SCONCE':'Standard SCMS';
  $('within').innerHTML=`<strong>${percent.toFixed(1)}% ${k}</strong> · ${(fraction(distribution,threshold)*100).toFixed(1)}% DisPerSE (dashed)`;
  $('median').textContent=d3.quantile(field.sorted,.5).toFixed(3)+' Mpc/h';
}
function thresholdChanged(){
  if($('outliers').checked){pin(-1);schedule()}
  chart();
}
function pass(i,opts){
  return field.distance[i]>opts.limit&&Math.abs(field.obs[i*3+2]-opts.centre)<=opts.half;
}
function pin(i){
  selection=i;$('pin').hidden=i<0;$('tag').hidden=i<0;
  if(i>=0){
    if(!$('cos').checked){$('cos').checked=true;updateLayers()}
    const values=(p,j)=>Array.from(p.subarray(3*j,3*j+3),v=>v.toFixed(2)).join(', ');
    const gap=field.distance[i].toFixed(3)+' Mpc/h';
    $('tag').textContent=gap;
    $('detail').innerHTML=`<strong>3D offset ${gap}</strong> &nbsp;·&nbsp; Sample ${fmt(i+1)}<br>With velocities (${values(field.obs,i)}) &nbsp; Without (${values(field.real,field.nearest[i])}) Mpc/h`;
    step=field.rank.indexOf(i);
  }
  schedule();
}
function pick(x,y,r=16){
  stop();const opts=settings();if(!opts.layers[2])return;
  let best=r*r,pick=-1;
  for(let i=0;i<field.n;i++)if(pass(i,opts)){
    const [u,v]=projected(field.obs,i);
    const d=(u-x)**2+(v-y)**2;
    if(d<best){best=d;pick=i}
  }
  pin(pick);
}
function next(dir){
  stop();const opts=settings();if(!opts.layers[2])return;
  for(let j=0;j<field.n;j++){
    step=selection<0&&j===0?0:(step+dir+field.n)%field.n;
    const i=field.rank[step];
    if(pass(i,opts)){pin(i);return}
  }
}

function animate(t){
  if(!playing||!visible||document.hidden)return;
  if(t-lastTime>30){
    yaw+=Math.min(80,t-lastTime)*.008;lastTime=t;draw();
  }
  frame=requestAnimationFrame(animate);
}
function stop(){
  playing=false;cancelAnimationFrame(frame);
  $('spin').textContent='Orbit';$('spin').setAttribute('aria-pressed','false');
}
function free(){ $('camera').value='free' }
function magnify(f,x=W*.5,y=H*.5){
  const z=clamp(zoom*f,.65,6),k=z/zoom;
  panX=clamp(panX*k+(x/W-.5)*(1-k),-2,2);
  panY=clamp(panY*k+(y/H-.51)*(1-k),-2,2);
  zoom=z;schedule();
}
function orient(a,b){
  free();yaw=(yaw+a)%360;tilt=clamp(tilt+b,-90,90);schedule();
}
function pan(x,y){
  panX=clamp(panX+x/W,-2,2);panY=clamp(panY+y/H,-2,2);schedule();
}
function controls(){
  const drag=new Map();
  let moved=false;
  const distance=()=>{
    const [a,b]=Array.from(drag.values());
    return Math.hypot(a.x-b.x,a.y-b.y);
  };
  space.addEventListener('pointerdown',e=>{
    if(e.button!==0)return;
    stop();space.setPointerCapture(e.pointerId);
    drag.set(e.pointerId,{x:e.clientX,y:e.clientY});moved=drag.size>1;
  });
  space.addEventListener('pointermove',e=>{
    const p=drag.get(e.pointerId);if(!p)return;
    const dx=e.clientX-p.x,dy=e.clientY-p.y;
    if(!moved&&Math.hypot(dx,dy)<3)return;
    moved=true;
    const before=drag.size===2?distance():0;
    p.x=e.clientX;p.y=e.clientY;
    if(drag.size===2){if(before>0)magnify(distance()/before);pan(dx/2,dy/2)}
    else if(e.shiftKey)pan(dx,dy);
    else orient(-dx*.32,dy*.32);
  });
  space.addEventListener('pointerup',e=>{
    if(!drag.has(e.pointerId))return;
    drag.delete(e.pointerId);
    if(!moved){
      const r=space.getBoundingClientRect();
      pick(e.clientX-r.left,e.clientY-r.top,e.pointerType==='touch'?24:15);
    }
  });
  space.addEventListener('lostpointercapture',e=>drag.delete(e.pointerId));
  space.addEventListener('wheel',e=>{
    if(!e.ctrlKey&&!e.shiftKey&&!$('wide').open)return;
    e.preventDefault();
    magnify(Math.exp(-clamp(e.deltaY||e.deltaX,-100,100)/340),e.offsetX,e.offsetY);
  },{passive:false});
  space.addEventListener('keydown',e=>{
    const d={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowDown:[0,1],ArrowUp:[0,-1]}[e.key];
    if(d){stop();e.shiftKey?pan(d[0]*20,d[1]*20):orient(d[0]*6,d[1]*6)}
    else if(e.key==='+'||e.key==='=')magnify(1.25);
    else if(e.key==='-')magnify(.8);
    else if(e.key==='Enter')pick(W/2,H/2,Infinity);
    else if(e.key==='Escape'&&selection>=0)pin(-1);
    else if(e.key==='['||e.key===']')next(e.key===']'?1:-1);
    else return;
    e.preventDefault();
  });
}
function updateLayers(){
  const opts=settings();
  ['halo','cos','mock'].forEach((k,i)=>$(k).disabled=opts.layers[i]&&opts.layers.filter(Boolean).length===1);
  $('outliers').disabled=!opts.layers[2];
  $('slab-centre').disabled=!$('section').checked;
  const z=+$('slab-centre').value;
  $('extent').textContent=$('section').checked?`${(z-6.25).toFixed(2)}–${(z+6.25).toFixed(2)} Mpc/h`:'All depths';
  const count=opts.layers[2]?fmt(field.n)+' gold samples':opts.layers[1]?fmt(field.m)+' blue samples':'131,727 haloes';
  $('guide').textContent=opts.layers[2]?'Drag to rotate. Select a gold point to measure the offset.':'Drag to rotate. Enable the gold layer to inspect offsets.';
  $('space').setAttribute('aria-label','3D Illustris-3 volume. '+count+' in the full cube. Use arrow keys to rotate.');
  if(selection>=0&&(!opts.layers[2]||!opts.layers[1]||!pass(selection,opts)))pin(-1);
  schedule();
}
function preset(name){
  if(!Object.hasOwn(presets,name))return;
  stop();[yaw,tilt]=presets[name];zoom=1;panX=panY=0;$('camera').value=name;schedule();
}
function restore(){
  const view=qs.get('view');
  if(view==='free'){
    free();yaw=param('a',40,-360,360);tilt=param('b',10,-90,90);
  }else preset(view||'paper');
  zoom=param('zoom',1,.65,6);panX=param('x',0,-2,2);panY=param('y',0,-2,2);
  const layers=qs.get('layers')||'111';
  if(/^[01]{3}$/.test(layers)&&layers!=='000')
    ['halo','cos','mock'].forEach((k,i)=>$(k).checked=layers[i]==='1');
  $('threshold').value=param('limit',1,0,20);
  $('outliers').checked=qs.get('highlight')==='1';
  $('section').checked=qs.has('z');$('slab-centre').value=param('z',37.5,6.25,68.75);
  const i=param('point',0,0,field.n)-1;
  if(Number.isInteger(i)&&i>=0&&$('mock').checked&&pass(i,settings()))pin(i);
}
function shareLink(){
  const u=new URL(location.href);u.hash='';
  const p=new URLSearchParams({method,view:$('camera').value,zoom:zoom.toFixed(4),x:panX.toFixed(5),y:panY.toFixed(5),
    layers:settings().layers.map(Number).join(''),limit:$('threshold').value});
  if(p.get('view')==='free'){p.set('a',(yaw%360).toFixed(3));p.set('b',tilt.toFixed(3))}
  if($('section').checked)p.set('z',$('slab-centre').value);
  if($('outliers').checked)p.set('highlight','1');
  if(selection>=0)p.set('point',selection+1);
  u.search=p;
  return u.href;
}
function save(){
  stop();
  const csv=['mock_sample,mock_x,mock_y,mock_z,cosmological_sample,cosmological_x,cosmological_y,cosmological_z,distance_Mpc_per_h'];
  const xyz=(p,i)=>[p[i*3].toFixed(5),p[i*3+1].toFixed(5),p[i*3+2].toFixed(5)];
  for(let i=0;i<field.n;i++){
    const j=field.nearest[i];
    csv.push([i+1,...xyz(field.obs,i),j+1,...xyz(field.real,j),field.distance[i].toFixed(7)].join(','));
  }
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([csv.join('\n')+'\n'],{type:'text/csv;charset=utf-8'}));
  a.download='illustris-3-'+method+'-Mpc-per-h.csv';a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),15000);
}
async function load(name,initial=false){
  const r=++revision;stop();$('lab').setAttribute('aria-busy','true');
  $('status').hidden=false;$('status').textContent='Loading the Illustris-3 volume…';
  try{
    const [cat,data,baseline]=await Promise.all([read('haloes'),read(name),read('disperse')]);
    if(r!==revision)return;
    const fresh=parse(data);
    if(!halo){halo=coords(cat,0,131727);distribution=new Float32Array(baseline).sort()}
    field=fresh;method=name;
    document.querySelectorAll('[data-method]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.method===name));
    $('instrument').hidden=false;$('takeaway').hidden=false;
    selection=-1;pin(-1);dimensions();
    if(initial)restore();
    $('status').hidden=true;updateLayers();chart();draw();
  }catch(e){
    if(r!==revision)return;
    console.error(e);
    $('status').hidden=false;$('status').textContent='Could not open the volume. The original figures are below. ';
    const retry=document.createElement('button');retry.textContent='Retry';retry.onclick=()=>load(name,initial);
    $('status').append(retry);
  }finally{if(r===revision)$('lab').setAttribute('aria-busy','false')}
}
function start(){
  if(!window.d3){$('status').textContent='Interactive graphics unavailable. The original figures are below.';return}
  document.querySelectorAll('[data-method]').forEach(b=>b.onclick=()=>load(b.dataset.method));
  $('spin').onclick=()=>{
    if(playing){stop();return}
    playing=true;free();$('spin').textContent='Pause';$('spin').setAttribute('aria-pressed','true');
    lastTime=performance.now();frame=requestAnimationFrame(animate);
  };
  $('camera').onchange=e=>preset(e.target.value);
  $('reset-view').onclick=()=>{
    preset('paper');pin(-1);
    for(const id of ['mock','cos','halo'])$(id).checked=true;
    $('outliers').checked=$('section').checked=false;$('slab-centre').value=37.5;$('threshold').value=1;
    updateLayers();chart();
  };
  $('enlarge').onclick=()=>magnify(1.25);$('shrink').onclick=()=>magnify(.8);
  const wide=$('wide'),expand=$('expand'),instrument=$('instrument');
  if(wide.showModal){
    expand.hidden=false;
    expand.onclick=()=>{
      if(wide.open){wide.close();return}
      wide.append(instrument);wide.showModal();
      expand.setAttribute('aria-label','Return to page');
      expand.focus({preventScroll:true});
    };
    wide.addEventListener('close',()=>{
      $('lab').append(instrument);
      expand.setAttribute('aria-label','Expand view');
      expand.focus({preventScroll:true});
    });
  }
  for(const k of ['halo','mock','cos','outliers','section'])$(k).onchange=updateLayers;
  $('slab-centre').oninput=updateLayers;
  $('threshold').oninput=thresholdChanged;
  $('clear').onclick=()=>pin(-1);
  $('save').onclick=save;
  $('share').onclick=async()=>{
    stop();const url=shareLink();
    try{
      await navigator.clipboard.writeText(url);$('share').textContent='Link copied';
      setTimeout(()=>$('share').textContent='Copy view link',1800);
    }catch{window.prompt('Copy this view link',url)}
  };
  initRenderer();controls();
  new ResizeObserver(()=>{if(field){dimensions();chart();schedule()}}).observe($('scene'));
  new IntersectionObserver(([e])=>{
    visible=e.isIntersecting;
    if(!visible)stop();else schedule();
  }).observe($('scene'));
  document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
  load(qs.get('method')==='standard'?'standard':'sconce',true);
}
start();
})();

