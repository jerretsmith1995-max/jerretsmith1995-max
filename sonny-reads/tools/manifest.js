// Lists every line the story friends need to say, read straight from app.html.
const fs=require('fs'),path=require('path');
const src=fs.readFileSync(path.join(__dirname,'..','app.html'),'utf8');
const cut=(a,b,close)=>{const i=src.indexOf(a),j=src.indexOf(b,i);return src.slice(i+a.length-1,j)+close;};
const NIGHTS=new Function('return '+cut('const NIGHTS=[','\n];',']'))();
const SAYS=new Function('return '+cut('const SAYS={','};\n','}'))();
const BUDDIES=new Function('return '+cut('const BUDDIES={','\n};','}'))();
const abcSrc=src.slice(src.indexOf('const ABC={'),src.indexOf('/* letter memory'));
const X=new Function(abcSrc+';return {ABC,abcLine,feedLine,parkLine,YUM,NOPE};')();
const extra={'l:nope':X.NOPE};X.YUM.forEach((y,n)=>extra['l:yum'+n]=y);
Object.keys(X.ABC).forEach(L=>{extra['abc:'+L]=X.abcLine(L);extra['feed:'+L]=X.feedLine(L);extra['park:'+L]=X.parkLine(L);});
const plain=t=>t.replace(/[*\[\]]/g,'');
const pages=[],words=new Set();
NIGHTS.forEach((N,i)=>{
  (N.keys||[]).forEach(k=>words.add(k.w.toLowerCase()));
  (N.sort||[]).forEach(r=>{words.add(r.yes[1]);words.add(r.no[1]);});
  (N.blend||[]).forEach(b=>words.add(b.w));
  N.story.forEach((p,j)=>{pages.push({id:`n${i+1}p${j+1}`,text:plain(p.t)});(p.t.match(/\[([^\]]+)\]/g)||[]).forEach(w=>words.add(w.slice(1,-1).toLowerCase()));});
});
const says=[...new Set(Object.values(SAYS).concat(['Sonny!','Meadow!','Dada!','Momma!']))];
const lines={};Object.keys(BUDDIES).forEach(k=>{lines[k]={hi:BUDDIES[k].hi};BUDDIES[k].yay.forEach((y,n)=>lines[k]['yay'+n]=y);});
const gSrc=src.slice(src.indexOf('/* AUDIO-LINES'),src.indexOf('/* END-AUDIO-LINES */'));
const G=new Function(gSrc+';return {STOMP,RHYME,GUESS,LINES2};')();
G.STOMP.forEach(x=>words.add(x[0]));G.RHYME.forEach(r=>[r[0],r[2],r[4]].forEach(w=>words.add(w)));G.GUESS.forEach(g=>words.add(g[0]));
Object.assign(extra,G.LINES2);G.RHYME.forEach(r=>{extra['rhyme:'+r[0]]=`Which one rhymes with ${r[0]}?`;});
const BOOKS=new Function(src.slice(src.indexOf('/* AUDIO-BOOKS'),src.indexOf('/* END-AUDIO-BOOKS */'))+';return BOOKS;')();
Object.values(BOOKS).forEach(b=>b.pages.forEach(p=>{['before','after'].forEach(k=>{extra[`b:${p.id}-${k}`]=p[k];});words.add(p.gold);p.spots.forEach(s=>words.add(s[0].toLowerCase()));}));
const split=G.GUESS.map(g=>g[0]);
process.stdout.write(JSON.stringify({pages,words:[...words].sort(),says,lines,extra,split},null,1));
