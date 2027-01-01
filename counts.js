// Reported counts Y conditional on true N. Parameters are illustrative.
function countLaw(mean, shape, sigma) {
  const p = [Math.pow(shape/(shape+mean),shape)];
  for(let n=1;n<161;n++) p[n] = p[n-1]*(n-1+shape)/n*mean/(mean+shape);
  const density = y=>p.reduce((s,v,n)=> s+v*Math.exp(-0.5*((y-n)/sigma)**2),0)/(Math.sqrt(2*Math.PI)*sigma);
  const intrinsic = mean + mean*mean/shape;
  return {p,density,intrinsic,observed:intrinsic+sigma*sigma};
}
if (typeof module !== 'undefined') module.exports=countLaw;
if (typeof document !== 'undefined') {
  const demo = document.querySelector('#count-law');
  const chart=demo.querySelector('svg'), ns=chart.namespaceURI;
  const draw=(tag,attr,txt='')=>{
    const e = document.createElementNS(ns,tag);
    for(const [k,v] of Object.entries(attr)) e.setAttribute(k,v);
    e.textContent=txt;chart.append(e);
  };
  const label=(x,y,txt,anchor='start',size=15,color='#203746')=>draw('text',{x,y,'font-size':size,'text-anchor':anchor,fill:color},txt);
  const shape=demo.querySelector('#shape'),noise=demo.querySelector('#noise');
  function update() {
    const k=+shape.value, s=+noise.value;
    const {p,density,intrinsic,observed}=countLaw(5,k,s);
    demo.querySelector('[for="shape"]').value=k;
    demo.querySelector('[for="noise"]').value=s.toFixed(2);
    chart.replaceChildren();
    const x=n=>51+(n+2)*23.4;
    for(let j=0;j<2;j++){
      const top=33+j*151, base=top+102;
      const h=j?0.5:0.2;
      const y=p=>base-p/h*100;
      label(4,top-10,j?'Density of the reported estimate':'Probability of each true count','start',16);
      for(const v of [0,h/2,h]){
        draw('path',{d:'M48 '+y(v)+'H477',stroke:'#bfcccc','stroke-width':1});
        label(40,y(v)+5,String(+v.toFixed(3)),'end',13);
      }
      for(let n=-2;n<=16;n+=2)label(x(n),base+18,String(n),'middle',13);
      if(!j) p.slice(0,17).forEach((v,n)=>{
        draw('path',{d:'M'+x(n)+' '+base+'V'+y(v),stroke:'#145878','stroke-width':2.6});
        draw('circle',{cx:x(n),cy:y(v),r:4,fill:'#2d8ba8',stroke:'#102d40','stroke-width':1.3});
      });
      else draw('path',{d:Array.from({length:721},(_,i)=>{const v=-2+i/40;return (i?'L':'M')+x(v).toFixed(2)+' '+y(density(v)).toFixed(2)}).join(' '),fill:'none',stroke:'#a5431d','stroke-width':2.5});
    }
    const summary='Variance of true counts '+intrinsic.toFixed(2)+' · Variance of estimates '+observed.toFixed(2);
    demo.querySelector('.count-stats').textContent=summary;
    chart.setAttribute('aria-label','Negative binomial counts with mean five. '+summary+'. The lower curve includes Gaussian measurement error of standard deviation '+s.toFixed(2)+'.');
  }
  for(const el of [shape,noise]) el.addEventListener('input',update);
  demo.querySelector('button').addEventListener('click',()=>{shape.value=5;noise.value=.25;update()});
  update();demo.hidden=false;
}
