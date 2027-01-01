// Independent catalogue illustrations for projects without an existing mark.
import {writeFileSync} from "node:fs"
const dest = new URL("../assets/images/software/", import.meta.url)
const ink="#102e4a",sky="#83d9dc",jade="#21859a",sun="#f8b640",paper="#fffaf0",hot="#f27550"
const seq=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join("")
const line=(d,c=paper,w=2)=>'<path d="'+d+'" fill="none" stroke="'+c+'" stroke-width="'+w+'"/>'
const fill=(d,c)=>'<path d="'+d+'" fill="'+c+'"/>'
const dot=(x,y,r,c=sun)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>'
const ring=(x,y,r,c=sky,w=1.8)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="none" stroke="'+c+'" stroke-width="'+w+'"/>'
const rot=(a,s)=>'<g transform="rotate('+a+' 48 48)">'+s+'</g>'
const star=(x,y,d,c=sun)=>'<g transform="translate('+x+' '+y+') scale('+d/10+')">'+fill("M-8 0Q-1-1 0-11Q1-1 8 0Q1 1 0 11Q-1 1-8 0",c)+'</g>'
const oval=(x,y,rx,ry,c,w=2)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+rx+'" ry="'+ry+'" fill="none" stroke="'+c+'" stroke-width="'+w+'"/>'
function make(name,title,s){
const svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="96" height="96" stroke-linecap="round" stroke-linejoin="round"><title>'+title+'</title>'+dot(48,48,46,ink)+s+'</svg>\n'
writeFileSync(new URL(name+'-emblem.svg',dest),svg)
}
make("elma","ELMA · A bar and its projected major axis",rot(-33,seq(4,i=>oval(48,48,36-5*i,24-6*i,[jade,sky,paper,sun][i]))+line("M8 48H88M18 43V53M78 43V53",sun,3)+dot(48,48,4,paper)))
make("spectralunmix","SpectralUnmix · Resolving a spectrum into components",line('M13 38Q22 38 25 26T37 26Q41 40 46 26T56 20Q60 29 66 30T76 40H82',paper,2.7)+line("M15 53H21C29 53 24 37 31 37S37 53 46 53H80",sun,3)+line('M19 65H37C45 65 43 43 51 43S56 65 64 65H78',sky,3)+line("M29 76H48C55 76 59 60 66 69L70 75",hot,3))
make("qrpca","qrpca · Orthogonal projections",rot(-27,line("M14 48H82M48 14V82M48 39H57V48",paper)+oval(48,48,32,13,jade)+seq(19,i=>dot(20+i*3,48+9*Math.sin(i*4.19)*Math.sin(i/18*3.14),1.7,sky))+line('M28 28V48M28 28H48',sun,1.6)+dot(28,28,4)))
make("galmask","galmask · A stellar contaminant masked in a spiral disc",rot(-22,oval(48,49,34,22,sky)+seq(2,i=>rot(i*180,line("M48 48C37 39 27 50 37 58S68 64 74 47Q76 33 53 28",paper,2.3)))+dot(48,48,5,sun))+dot(63,32,14,ink)+ring(63,32,12,hot)+star(63,32,8))
make("yonder","Yonder · Denoising a trace",line("M16 41L20 43 24 34 26 40 30 33 33 43 37 23 40 30 44 16 47 30 51 26 54 44 57 32 63 41 68 27 70 39 77 40",sky,2.3)+line("M16 65C37 65 36 39 45 39S49 67 61 58 69 64 77 64",sun,3.5)+line("M28 74H68",jade))
make("logit","LOGIT · Binary observations and a sigmoid",line("M14 66H26C56 66 40 30 69 30H82",paper,3.3)+seq(7,i=>dot(22+i*6,74,2.2,sky)+dot(37+i*6,22,2.2,sun))+line("M48 42V54M42 48H54",hot,2.6))
make("cosmoabc","CosmoABC · Successive populations",seq(3,i=>rot(-30,oval(48+i*2,48+i*2,37-11*i,27-9*i,[jade,sky,sun][i],2)+seq(13,j=>{let a=j*2.4;return dot(48+i*2+(34-10*i)*Math.cos(a),48+i*2+(23-8*i)*Math.sin(a),1.9,[sky,paper,sun][i])})))+star(55,50,6))
make("amada","AMADA · A selection across parallel axes",seq(4,i=>line('M'+(22+i*17)+' '+(26-8*Math.sin(i))+'v48',sky))+line("M22 35L39 54 56 21 73 41M22 59L39 33 56 45 73 64M22 65L39 42 56 35 73 32",jade)+line("M22 45L39 25 56 54 73 43",sun,2.8)+[45,25,54,43].map((y,i)=>dot(22+17*i,y,3.1,paper)).join(''))
make("cosmophotoz","CosmoPhotoz · A break moving through passbands",seq(5,i=>fill('M'+(16+i*13)+' 64v-23q0-6 5-6t5 6v23Z',[jade,sky,paper,sun,hot][i]))+line("M15 56L36 49 39 28 60 21 79 33",sun,2.5)+line("M29 72H66L60 67M66 72L60 77",paper))
make("actsnclass","ActSNClass · Selecting a light curve for follow-up",line("M13 64C28 63 24 20 38 22S56 65 82 59",sky,3)+line("M14 68C37 68 34 33 48 33S64 66 76 70",paper)+dot(30,32,3)+dot(63,52,3)+dot(73,61,3)+dot(47,33,4,hot)+ring(47,33,9,sun,2)+star(68,24,8))
const nodes=[[18,35],[29,22],[44,37],[58,21],[72,39],[48,54],[65,66],[33,73],[25,53]]
make("graph-clustering","Graph clustering · A path through a spectral graph",line("M18 35L44 37 72 39 65 66 33 73 48 54 25 53 44 37 48 54M29 22L58 21",jade)+line('M'+nodes.join(' '),sun,3)+nodes.map(([x,y],i)=>dot(x,y,4,i%3?paper:hot)).join(''))
make("ridges","Ridges · A density ridge on a field",seq(5,i=>line("M"+(13+4*i)+" "+(53+4*i)+"C33 "+(6+6*i)+" 54 "+(69+6*i)+" "+(68+4*i)+" "+(20+4*i),i==2?sun:sky,i==2?3:1.45))+dot(21,61,3.6)+dot(76,28,3.6))
make("elephant","ELEPHANT · A hostless transient and an elephant in profile",line("M18 56C11 22 48 9 61 31C68 31 74 38 73 52V65Q72 76 81 63M70 56Q57 63 56 75H44V57M38 55V75H26V57",sky,3.6)+fill("M57 34Q44 19 34 35Q30 50 47 56Q58 47 57 34",jade)+dot(64,41,2.7,paper)+star(71,20,10,sun))
make("fink-kilonova-module","Fink · A compact binary and fading light",rot(-35,oval(48,48,35,10,sky)+oval(48,48,27,17,jade)+dot(38,46,6,paper)+dot(57,49,7,hot))+star(48,44,18,sun)+line("M21 70L28 57 32 66 42 70 60 74",paper,2.4))

