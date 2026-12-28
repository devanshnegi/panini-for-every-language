/* Turn text typed in English letters into its own script. Same method as langrules/translit.py. No AI, nothing is sent. */
(function(root){
const BEAM=16,BACKOFF=.4,UNSEEN=1e-7,own=(o,k)=>o&&Object.hasOwn(o,k)?o[k]:null,order=(a,b)=>{const x=[...a],y=[...b];for(let i=0;i<Math.min(x.length,y.length);i++)if(x[i]!==y[i])return x[i].codePointAt(0)-y[i].codePointAt(0);return x.length-y.length};
function chance(next,h,u){let w=1;for(let k=h.length;k>=0;k--){const row=own(next,h.slice(h.length-k).join(' '));if(row&&own(row,u))return w*row[u]/row['#'];w*=BACKOFF}return UNSEEN}
function decode(m,word){const st=Array.from({length:word.length+1},()=>new Map());st[0].set('^',new Map([['',0]]));
 for(let i=0;i<word.length;i++){const flat=[];for(const[h,outs]of st[i])for(const[o,s]of outs)flat.push([s,h,o]);flat.sort((a,b)=>b[0]-a[0]||order(a[2],b[2]));
  for(const[s0,h0,o]of flat.slice(0,BEAM)){const h=h0.split(' ');for(let n=1;n<4&&i+n<=word.length;n++){const t=word.slice(i,i+n);for(const to of own(m.units,t)||[]){const u=t+'>'+to,k=[...h,u].slice(-(m.order-1)).join(' ');if(!st[i+n].has(k))st[i+n].set(k,new Map());const slot=st[i+n].get(k),s=s0+Math.log(chance(m.next,h,u));if(s>(slot.get(o+to)??-1e9))slot.set(o+to,s)}}}}
 const end=new Map();for(const[h,outs]of st[word.length])for(const[o,s]of outs){const v=s+Math.log(chance(m.next,h.split(' '),'$'));end.set(o,Math.max(v,end.get(o)??-1e9))}
 return[...end].sort((a,b)=>b[1]-a[1]||order(a[0],b[0])).slice(0,5)}
function ready(m){if(m.ready)return m;m.names=m.common.split(' ');m.place=new Map(m.names.map((w,i)=>[w,i]));m.follow=new Map(Object.entries(m.pairs).map(([a,r])=>{const x=new Map();for(let i=0;i<r.length;i+=2)x.set(r[i],r[i+1]);return[+a,x]}));m.ready=true;return m}
function candidates(m,typed){const w=typed.normalize('NFC').toLowerCase(),g=decode(m,w),l=own(m.typed,w)||[];let out=new Map(),t=0,many=0;for(const[,s]of g)t+=Math.exp(s-g[0][1]);for(const[c,s]of g)out.set(c,Math.exp(s-g[0][1])/t);for(let i=1;i<l.length;i+=2)many+=l[i];
 if(many){const share=many/(many+1);for(const[c,v]of out)out.set(c,v*(1-share));for(let i=0;i<l.length;i+=2)out.set(l[i],(out.get(l[i])||0)+share*l[i+1]/many)}
 const r=[...out].map(([c,v])=>[c,Math.log(v)]).sort((a,b)=>b[1]-a[1]||order(a[0],b[0])).slice(0,8);return r.length?r:[[typed,0]]}
function follows(m,b,c){const p=m.place.get(c),one=((p===undefined?0:m.counts[p])+.1)/m.total,q=b===null?undefined:m.place.get(b);if(q===undefined)return Math.log(one);const pair=p===undefined?0:m.follow.get(q)?.get(p)||0;return Math.log(.6*pair/(m.counts[q]*m.pair_share)+.4*one)}
const better=(a,b)=>a[0]-b[0]||order(a[1],b[1]);
function choose(m,typed){const ls=typed.map(w=>candidates(m,w)),W=m.weight,best=[new Map(ls[0].map(([c,s])=>[c,s+W*follows(m,null,c)]))],back=[];
 for(let i=1;i<ls.length;i++){const now=new Map(),link=new Map();for(const[c,s]of ls[i]){let top=null;for(const[b,v]of best[i-1]){const x=[v+s+W*follows(m,b,c),b];if(!top||better(x,top)>0)top=x}now.set(c,top[0]);link.set(c,top[1])}best.push(now);back.push(link)}
 let end=null;for(const[c,v]of best.at(-1))if(!end||better([v,c],end)>0)end=[v,c];const path=[end[1]];for(const l of back.reverse())path.push(l.get(path.at(-1)));path.reverse();
 return ls.map((o,i)=>{const sc=o.map(([c,s])=>[c,s+W*(follows(m,i?path[i-1]:null,c)+(i+1<path.length?follows(m,c,path[i+1]):0))]),top=Math.max(...sc.map(x=>x[1]));let t=0;for(const x of sc)t+=Math.exp(x[1]-top);const me=sc.find(x=>x[0]===path[i])[1];return[path[i],Math.exp(me-top)/t,sc.filter(x=>x[0]!==path[i]).sort((a,b)=>b[1]-a[1]||order(a[0],b[0])).slice(0,3).map(x=>x[0])]})}
/* Returns pieces in order: {plain} for spaces, numbers and marks, or {typed, best, others, sure} for a word. */
function text(m,t){ready(m);const parts=t.normalize('NFC').split(/([A-Za-z]+)/),runs=[[]],out=parts.map(p=>({plain:p})),show=c=>own(m.joined,c)||c;parts.forEach((p,i)=>{if(i%2)runs.at(-1).push(i);else if(p.trim())runs.push([])});
 for(const r of runs)if(r.length)choose(m,r.map(i=>parts[i])).forEach(([c,p,o],k)=>{out[r[k]]={typed:parts[r[k]],best:show(c),others:o.map(show),sure:p>=m.sure_at}});return out.filter(x=>x.plain!=='')}
const api={text,word:(m,w)=>text(m,w)[0]};if(typeof module!=='undefined')module.exports=api;else root.Translit=api})(globalThis);
