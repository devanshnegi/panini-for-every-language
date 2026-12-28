/* Panini for Every Language: a small library for web pages and Node 18 or later. No keys and nothing sent anywhere except file downloads.
   import { open } from './panini.mjs'; const p = open('https://YOUR-SITE/'); */
const nf=s=>String(s??'').normalize('NFC').trim();
export function open(base='./'){
if(!base.endsWith('/'))base+='/';const memo={};
const get=u=>memo[u]??=fetch(base+u).then(r=>{if(!r.ok)throw Error(`Could not load ${u} (${r.status})`);return r.json()}).catch(e=>{delete memo[u];throw e});
const safe=c=>{if(!/^[a-z]{3}$/.test(c))throw Error('Use a three-letter language code');return c};
/* The same decision as langrules/learned.py */
function make(p,word,tag){const t=p?.tags[tag],w=nf(word);if(!t||!w)return null;if(Object.hasOwn(t.words,w))return{forms:t.words[w],listed:true,score:t.score};
 const c=[...w],none={forms:[],score:t.score},how=t.how||'ending',start=how==='start';let key=null;
 for(let k=Math.min(6,c.length);k>=0;k--){const x=start?c.slice(0,k).join(''):c.slice(c.length-k).join('');if(Object.hasOwn(t.rules,x)){key=x;break}}if(key===null)return none;
 const r=t.rules[key],parts=[],did=[],put=(k,x)=>{if(x)parts.push([k,x])},swap=(o,n)=>o&&n?`change “${o}” to “${n}”`:o?`remove “${o}”`:`add “${n}”`;
 if(how==='inside'){put('ins',r[0]);if(r[0])did.push(`put “${r[0]}” in front`);let last=0;for(const[back,o,n]of r[1]){const i=c.length-back;if(i<last||!c.slice(i).join('').startsWith(o))return none;put('',c.slice(last,i).join(''));put('del',o);put('ins',n);did.push(swap(o,n));last=i+[...o].length}put('',c.slice(last).join(''))}
 else{const[far,cut,add]=r;if(start?!w.startsWith(cut):!w.endsWith(cut))return none;const mid=start?w.slice(cut.length):w.slice(0,w.length-cut.length);
  if(start){put('del',cut);put('ins',add);put('',mid);put('ins',far)}else{put('ins',far);put('',mid);put('del',cut);put('ins',add)}
  if(far)did.push(`put “${far}” ${start?'at the end':'in front'}`);if(cut||add)did.push(swap(cut,add)+(start?' at the start':' at the end'))}
 return{strong:t.strong.includes(key),forms:[parts.filter(x=>x[0]!=='del').map(x=>x[1]).join('')],parts,score:t.score,why:`${key?`Rule for words ${start?'starting with':'ending in'} “${key}”`:'General rule'}: ${did.join(', ')||'no change'}.`}}

const pack=async c=>{const r=await get(`api/v1/rules/${safe(c)}.json`);return{...r,tags:Object.fromEntries(Object.entries(r.form_types).map(([k,t])=>[k,{words:t.exceptions,rules:t.rules,score:t.score,strong:t.strong_rules,how:t.kind}]))}};
/* The same decision as langrules/recognise.py */
const rd=n=>get('data/recognise/'+n);
function scriptOf(rg,ch){const c=ch.codePointAt(0);let a=0,b=rg.length;while(a<b){const m=(a+b)>>1;rg[m][0]<=c?a=m+1:b=m}return rg[a-1][1]}
async function recognise(text){text=[...String(text)].slice(0,5000).join('').normalize('NFC');const rg=await rd('scripts.json'),ix=await rd('index.json'),n={};for(const c of text){const s=scriptOf(rg,c);if(!['Zyyy','Zinh','Zzzz'].includes(s))n[s]=(n[s]||0)+1}
 if(n.Hira||n.Kana){n.Jpan=(n.Hira||0)+(n.Kana||0)+(n.Hani||0);delete n.Hira;delete n.Kana;delete n.Hani}const sum=Object.values(n).reduce((a,b)=>a+b,0),sc=Object.entries(n).sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:1));if(!sc.length)return{languages:[],sure:false,why:'There are no letters to look at.'};
 const main=sc[0][0];if(!ix.scripts[main])return{script:main,languages:[],sure:false,why:'No language was learned for this script.'};const ok=main==='Jpan'?['Hira','Kana','Hani']:[main,'Zinh'],part=[...text].map(c=>ok.includes(scriptOf(rg,c))||"'’ʼ".includes(c)?c:' ').join('').toLowerCase();
 const seen=new Map();let total=0;for(const m of part.matchAll(/[\p{L}\p{Nl}\p{No}](?:[\p{L}\p{Nl}\p{No}]|[\u0300-\u036f\u0900-\u0d7f\u0e00-\u0fff\u1000-\u109f\u1780-\u17ff'’ʼ])*/gu)){const w=[' ',...m[0],' '];for(let k=1;k<4;k++)for(let i=0;i+k<=w.length;i++){const x=w.slice(i,i+k).join('');if(x!==' '){seen.set(x,(seen.get(x)||0)+1);total++}}}total||=1;
 const tb=await rd(main+'.json'),rk=Object.entries(tb).map(([c,t])=>{let s=0;for(const[x,k]of seen)s+=k*(t[x]??85);return[s/total,c]}).sort((a,b)=>a[0]-b[0]||(a[1]<b[1]?-1:1)),out={script:main,languages:rk.slice(0,3).map(x=>({code:x[1],...ix.languages[x[1]]})),sure:false};
 out.why=sc.length>1&&Math.round(100*sc[1][1]/sum)>=15?'The text mixes scripts, so it may mix languages. The guess is for the main script only.':sc[0][1]<12?'The text is too short.':rk.length===1?'Only one language was learned for this script, so others were not compared.':(rk[1][0]-rk[0][0])*total<160?'Two or more languages fit about equally well.':rk[0][0]>68?'The text does not look much like any language learned. It may be romanised, mixed or missing from the list.':'';if(!out.why){out.sure=true;out.why='One language fits clearly better than the others learned.'}return out}

return{
/** Everything known about a language. null means unknown. */
async language(code){const c=(await get('api/v1/codes.json'))[code];if(!c)throw Error('Unknown code');return get('api/v1/'+c.registry)},
async formTypes(code){const p=await pack(code);return Object.entries(p.form_types).map(([id,t])=>({id,meaning:t.meaning,score:t.score}))},
/** Build a word form. Empty forms means no rule covers the word. */
async makeForm(code,word,type){const p=await pack(code),m=make(p,word,type);if(!m)throw Error('Unknown form type or empty word');return{forms:m.forms,score:m.score,strong_rule:m.listed?null:!!m.strong,origin:m.listed?'listed exception':'predicted by rule',why:m.why||null,licence:p.licence}},
/** agrees, differs_so_review or cannot_judge. A difference does not prove an error. */
async checkForm(code,word,type,given){const m=await this.makeForm(code,word,type),same=m.forms.some(f=>f.toLowerCase()===nf(given).toLowerCase());return{...m,verdict:same?'agrees':m.forms.length&&(m.score>=70||m.strong_rule||m.origin==='listed exception')?'differs_so_review':'cannot_judge'}},
/** Guess the language of a text. Read sure and why. */
recognise}}
