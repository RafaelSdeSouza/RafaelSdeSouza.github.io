// Small two-ink illustrations. Each motif corresponds to a field or action.
import { mkdirSync, writeFileSync } from 'node:fs';
const url = new URL('../assets/images/marks/',import.meta.url);
mkdirSync(url,{recursive:true});
const rust='#b34c24', teal='#12394c', ochre='#e5a065';
const path=(d,c=teal,w=1.65)=>'<path d="'+d+'" stroke="'+c+'" stroke-width="'+w+'"/>';
const dot=(x,y,r=2.25,c=rust)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+c+'"/>';
const ring=(x,y,r,c=teal)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" stroke="'+c+'"/>';
const repeat=(n,fn)=>Array.from({length:n},(_,i)=>fn(i)).join('');
const star=(x,y,r,c=rust)=>'<g transform="translate('+x+' '+y+') scale('+r/10+')"><path d="M0-10Q1-1 8 0Q1 1 0 10Q-1 1-8 0Q-1-1 0-10Z" fill="'+c+'"/></g>';
const ellipse=(x,y,w,h,a,c=teal)=>'<ellipse cx="'+x+'" cy="'+y+'" rx="'+w+'" ry="'+h+'" transform="rotate('+a+' '+x+' '+y+')" stroke="'+c+'"/>';
const profile=path('M3 37C15 37 13 12 19 12S24 29 28 29 32 19 36 19 39 37 49 37')+path('M3 40H49M19 7V34M36 13V34',rust,1.2)+dot(19,12)+dot(36,19);
const web=path('M4 15Q14 28 24 23T46 5M9 44Q10 31 24 23Q30 36 48 36M24 23Q19 12 18 5M24 23L29 47M46 5Q32 23 48 36')+
[[4,15],[12,22],[24,23],[9,44],[12,35],[46,5],[18,5],[48,36],[29,47],[32,32],[39,20]].map(([x,y],i)=>dot(x,y,i===2?4:2,i%3?rust:teal)).join('');
const spiral=repeat(3,i=>'<g transform="rotate('+i*120+' 26 26)">'+path('M26 26C35 29 39 18 31 12S9 11 7 24',i===0?rust:teal)+dot(13,12,1.4)+dot(5,29,1.2,teal)+'</g>')+dot(26,26,3.6);
const marks={
 'line-profiles':profile,
 'models':path('M4 40C21 39 19 15 47 11M5 47C24 47 29 23 49 20',rust,1.12)+path('M3 44C27 42 21 21 48 15')+[[9,43],[12,36],[19,42],[25,27],[30,26],[32,13],[40,20],[43,8]].map(([x,y])=>dot(x,y,2)).join(''),
 'surveys':path('M7 42L13 6Q34 10 46 31L7 42ZM12 15Q26 17 37 34M9 26Q21 27 27 37M7 42L31 14')+dot(17,13)+dot(29,23,3)+star(18,33,6),
 'computing':repeat(3,i=>path('M5 '+(15+i*10)+'l20 -10 21 10-21 10Z',i==1?rust:teal))+path('M5 15V35M25 25V45M46 15V35')+dot(25,15),
 'galaxies':spiral,
 'galaxy-populations':repeat(5,i=>star([7,13,26,38,44][i],[32,15,28,36,9][i],[4,7,14,8,5][i],i%2?teal:rust))+path('M3 44H49M7 47V44M26 47V44M44 47V44',teal,1.3),
 'clusters':repeat(48,i=>{const a=i*2.4,r=Math.sqrt(i)*3;return dot((26+Math.cos(a)*r).toFixed(2),(26+Math.sin(a)*r).toFixed(2),i<13?2:1.35,i%4&&i>8?teal:rust)}),
 'milky-way':ellipse(26,26,24,12,-28)+ellipse(26,26,16,7,-28)+path('M6 38Q21 34 39 8M31 11L39 8V16',rust)+star(26,26,7)+dot(12,42),
 'transients':star(24,24,22,teal)+path('M6 7L15 16M32 32L45 45M6 41L15 32M33 15L42 6M33 24H48M2 24H12',rust)+dot(24,24,3,ochre),
 'cosmology':web,
 'nuclear':repeat(3,i=>ellipse(26,26,22,8,i*60-30,i===1?rust:teal))+dot(26,26,4)+dot(45,15,2.5,teal),
 'first-stars':path('M4 39H47M11 45H39M10 39A16 16 0 0 1 42 39')+star(25,16,13)+star(43,10,5)+star(7,23,5,teal)+dot(16,9,1.4),
 'fields':repeat(2,i=>'<g transform="translate(26 26) scale('+(i?-1:1)+' 1)">'+path('M0 13C27 34 29 -34 0 -13M0 13C15 18 17 -18 0 -13')+'</g>')+path('M26 5V47',rust,2)+dot(26,26,4),
 'history':path('M25 46V16M25 28L16 20M25 36L36 25M12 46Q26 42 41 46M25 36C10 36 4 29 9 20Q7 13 17 11Q26 -1 34 10Q47 10 44 23Q50 36 25 36')+dot(16,20)+dot(36,25)+dot(25,16),
 'clinical':path('M3 27H14L19 18 25 39 30 11 35 27H49',rust,2)+path('M9 20A19 19 0 0 1 44 20M9 33A19 19 0 0 0 44 33'),
 'collaboration':path('M4 13Q12 8 26 17Q39 8 48 13V40Q36 36 26 44Q13 36 4 40ZM26 17V44M10 20L20 23M10 27L20 30')+star(37,25,8)+dot(37,5,2),
 'programme':ring(26,26,18)+path('M26 2V9M26 43V50M2 26H9M43 26H50M14 38L21 21 38 14 31 31Z')+path('M14 38L26 26 38 14',rust,2)+dot(26,26,3),
 'research':ellipse(26,26,24,10,-31)+ring(26,26,17)+star(26,26,11)+dot(43,14,3),
 'publications':path('M6 14H33V46H6ZM12 9H39V41M18 4H45V36M12 35H27M12 40H22')+path('M12 29L16 21 20 26 26 19',rust,2),
 'software':path('M15 12L4 26 15 40M37 12L48 26 37 40')+path('M32 6L20 46',rust,2.2)+dot(26,26,3),
 'coin':repeat(5,i=>'<g transform="rotate('+72*i+' 26 26)">'+ring(26,14,9)+dot(26,6,2.6)+'</g>')+dot(26,26,2,teal),
 'people':path('M4 42V36Q11 27 17 34M35 34Q41 27 48 36V42M15 46V36Q26 23 37 36V46')+ring(26,17,7,rust)+ring(11,23,4.5)+ring(41,23,4.5),
 'writing':path('M6 46L12 29 35 5 46 16 22 40Z M12 29L22 40M30 10L41 21M17 34L38 13')+star(12,13,9)+dot(43,36,2),
 'about':ring(26,26,22)+ring(26,20,8)+path('M11 41Q26 21 41 41')+star(42,11,9),
 'contact':path('M5 21L47 6 33 46 25 30ZM25 30L47 6M25 30L13 42 14 25')+star(11,10,7),
 'contributions':star(26,24,22,teal)+star(43,36,10)+star(8,13,6)+path('M12 45H42',rust),
 'sagui':repeat(3,i=>ellipse(26,15+10*i,21,9,-12,i===1?rust:teal))+star(25,14,8)+dot(36,31,2),
 'capivara':path('M26 3L46 14V37L26 49 6 37V14ZM6 14L26 26 46 14M26 26V49M16 9L36 20V43M36 9L16 20V43')+path('M8 31L12 27 16 34 21 24 26 35 34 27 38 30 44 23',rust,2.3),
 'radialpaths':path('M4 26C4 10 14 5 25 13S48 6 48 24 36 46 26 40 4 48 4 26Z')+ellipse(15,25,8,11,14)+ellipse(36,28,8,10,-28)+path('M27 10Q21 26 26 43',rust)+dot(15,25,3)+dot(36,28,3),
 'spectropath':profile,
 'sconce':web
};
for(const [name,g] of Object.entries(marks)){
 writeFileSync(new URL(name+'.svg',url),'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 52 52" fill="none" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.6">'+g+'</svg>\n');
}
