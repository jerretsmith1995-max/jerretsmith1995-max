// Reads the creature drawings (and Grumble) and lists their shapes for clay.py. Eyes stay in the app.
const fs=require('fs'),path=require('path'),{chromium}=require('playwright');
const root=path.join(__dirname,'..','..'),tmp=process.argv[2]||'.';
const CREATURE=new Function(fs.readFileSync(path.join(root,'parts/creatures.js'),'utf8')+';return CREATURE;')();
const app=fs.readFileSync(path.join(root,'app.html'),'utf8');
const g=/const GRUMBLE=`([\s\S]*?)`;/.exec(app);
(async()=>{
  const b=await chromium.launch(),p=await b.newPage({viewport:{width:1000,height:1000}});
  const read=(svg)=>p.evaluate(svg=>{
    document.body.innerHTML=svg;const s=document.querySelector('svg'),items=[];const skip=new Set();
    const all=[...s.querySelectorAll('path,circle,ellipse,polygon,rect')];
    all.forEach(w=>{ // the same rule the app uses to find eyes
      const q=w.nextElementSibling;if(w.getAttribute('fill')!=='#fff'||!q||q.getAttribute('fill')!=='#1d1b3a'||q.tagName!==w.tagName)return;
      const big=w.tagName==='circle'?+w.getAttribute('r'):+w.getAttribute('width')/2;if(big<1.8)return;
      skip.add(w);skip.add(q);const h=q.nextElementSibling;if(h&&h.tagName==='circle'&&h.getAttribute('fill')==='#fff'&&+h.getAttribute('r')<1.5)skip.add(h);
    });
    for(const n of all){
      if(skip.has(n)||n.closest('clipPath')||n.closest('[clip-path]'))continue;
      const a=k=>n.getAttribute(k),f=k=>+a(k)||0,rot=/rotate\((-?[\d.]+)/.exec(a('transform')||''),bb=n.getBBox(),small=Math.min(bb.width,bb.height);
      if(n.closest('.body')){items.push({t:'body',d:a('d'),fill:a('fill')});continue;}
      if(n.tagName==='circle'||n.tagName==='ellipse'){
        if(a('stroke')){let d='';for(let i=0;i<=24;i++){const t=i/24*Math.PI*2;d+=(i?'L':'M')+(f('cx')+f('r')*Math.cos(t)).toFixed(2)+' '+(f('cy')+f('r')*Math.sin(t)).toFixed(2);}items.push({t:'stroke',d,stroke:a('stroke'),w:f('stroke-width')});}
        if(a('fill')!=='none')items.push({t:'ellipse',cx:f('cx'),cy:f('cy'),rx:f('rx')||f('r'),ry:f('ry')||f('r'),fill:a('fill'),rot:rot?+rot[1]:0});}
      else if(n.tagName==='polygon'){const q=a('points').trim().split(/[\s,]+/);let d='';for(let i=0;i<q.length;i+=2)d+=(i?'L':'M')+q[i]+' '+q[i+1];items.push({t:'fill',d:d+'Z',fill:a('fill'),small});}
      else if(n.tagName==='rect'){const x=f('x'),y=f('y'),w=f('width'),h=f('height');items.push({t:'fill',d:`M${x} ${y}H${x+w}V${y+h}H${x}Z`,fill:a('fill'),small});}
      else if(a('stroke')&&(a('fill')==='none'||!a('fill')))items.push({t:'stroke',d:a('d'),stroke:a('stroke'),w:f('stroke-width')});
      else items.push({t:'fill',d:a('d'),fill:a('fill'),small});
    }
    const clip=s.querySelector('[clip-path]');return {items,clip:clip?clip.innerHTML:null,body:(s.querySelector('.body path')||{getAttribute(){}}).getAttribute('fill')};
  },svg);
  const out={};
  for(const [L,svg] of Object.entries(CREATURE)){
    const r=await read(svg);out[L]={items:r.items};
    if(r.clip){ // stripes: painted flat, projected onto the body in Blender
      await p.setContent(`<body style="margin:0"><svg width="1000" height="1000" viewBox="0 0 100 100"><rect width="100" height="100" fill="${r.body}"/>${r.clip}</svg>`);
      out[L].tex=path.resolve(tmp,`stripes-${L}.png`);await p.screenshot({path:out[L].tex});
    }
  }
  await b.close();process.stdout.write(JSON.stringify(out));
})();
