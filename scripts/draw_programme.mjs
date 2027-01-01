// Four conceptual diagrams. Geometry is deterministic and contains no observed data.
import { writeFileSync } from 'node:fs'
const path = new URL('../assets/images/observatory/', import.meta.url)
let parts=[], seed=91829
const random=()=> (seed=(Math.imul(1664525,seed)+1013904223)>>>0)/4294967296
const {PI,cos,sin,pow,exp}=Math
const rust='#a04a2a', dark='#192733', light='#d89866'
const f=x=>Number(x.toFixed(2))
function line(points,c=dark,w=0.72,a=1){
  parts.push('<path d="M'+points.map(p=>p.map(f).join(' ')).join('L')+'" stroke="'+c+'" stroke-width="'+w+'" opacity="'+a+'"/>')
}
function dot(x,y,r,c=rust,a=1){parts.push('<circle cx="'+f(x)+'" cy="'+f(y)+'" r="'+f(r)+'" fill="'+c+'" opacity="'+f(a)+'"/>')}
function series(n,fun){ return Array.from({length:n+1},(_,i)=>fun(i/n)) }
function save(name,transform=''){
  const data='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 280 136" fill="none"><g transform="translate(140 68) '+transform+'">'+parts.join('')+'</g></svg>'
  writeFileSync(new URL(name+'.svg',path),data+'\n')
  parts=[]
}
for (const q of [1,-1]){
  for (let j=0;j<14;j++){
    const k=10+j*6.05
    line(series(96,t=>[q*k*pow(sin(t*PI),3),-k*1.88*cos(t*PI)*pow(sin(t*PI),2)]),j%4===1?rust:dark,j%4===1?1.18:.78)
  }
}
line([[0,-61],[0,61]],rust,.6)
dot(0,0,7,dark)
dot(0,0,4,light)
save('magnetism','rotate(-12)')
for (let i=0;i<2300;i++){
  let r=90*pow(random(),1.3),q=(i%2)*PI+3.75*Math.log(1+r/19)+(random()+random()-1)*.75
  if(i%6===0)q=random()*2*PI
  dot(r*cos(q),.59*r*sin(q),.28+random()*.91,i%4==1||r<12?rust:dark,.4+random()*.6)
}
for(let c of [0,PI])line(series(150,t=>[t*90*cos(c+3.75*Math.log(1+t*90/19)),t*53*sin(c+3.75*Math.log(1+t*90/19))]),rust,.85)
save('spiral','rotate(-16)')
function surface(x,y){
  let s=exp(-.5*(pow((x-.28)/.27,2)+pow((y+.18)/.35,2)))+.55*exp(-.5*(pow((x+.48)/.26,2)+pow((y-.15)/.24,2)))
  return [(x+y)*52,(y-x)*20+24-s*74]
}
for(let j=0;j<=24;j++){
  let u=j/12-1
  line(series(65,t=>surface(2*t-1,u)),dark,.78)
  line(series(65,t=>surface(u,2*t-1)),rust,.76)
}
save('density')
const nodes=[]
for (let k=0;k<5;k++){
  const [u,v]=[[-64,15],[-27,-32],[4,37],[42,-17],[71,20]][k]
  for(let j=0;j<14;j++){
    let r=3+random()*26,b=random()*PI*2
    nodes.push([u+r*cos(b),v+.94*r*sin(b)])
  }
}
for(let i=0;i<nodes.length;i++)for(let j=i+1;j<nodes.length;j++){
  const d=Math.hypot(nodes[i][0]-nodes[j][0],nodes[i][1]-nodes[j][1])
  if (d<24 || (d<76 && random()<.034))line([nodes[i],nodes[j]],d>30?rust:dark,.66,d>30?.8:.62)
}
nodes.forEach(([x,y],i)=>dot(x,y,i%6==0?3.5:1.6,i%3==0?rust:dark))
save('network')
