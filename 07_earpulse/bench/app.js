'use strict';
const by=id=>document.getElementById(id),all=q=>Array.from(document.querySelectorAll(q));
const text=(id,msg)=>by(id).textContent=msg;
by('clip').src=data.clip;by('variantPhoto').src=data.pv;
const ep=new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(atob(data.wasm),c=>c.charCodeAt(0))),{}).exports;
let capture=null;
let page='pulse',result=[],board='Eye',side=0,focus='U1',variant='nfc';
function mark(el,v){el.setAttribute('aria-pressed',v?'true':'false')}
function change(name){
  page=name;
  all('.tabs button').forEach(b=>{let active=name===b.dataset.page;mark(b,active);by(b.dataset.page).hidden=!active;});
  if(page==='pulse')simulate();else if(page==='board')map();else if(page==='build'){view=variant==='pv'?1:0;renderKit()}else drawPower();
}
all('.tabs button').forEach(b=>b.onclick=()=>change(b.dataset.page));
const specs=[
  ['bpm','True pulse',40,165,1,0,'bpm'],['depth','Peak modulation',0,.30,.005,3,'%'],
  ['dc','Photocurrent',.5,32,.01,2,'nA'],['dark','84 bpm shadow',0,.4,.005,3,'%'],
  ['shared','Shadow seen by reference',0,100,5,0,'%']
];
const presets=[[72,.1,8.47,0,100],[72,.1,8.47,.135,100],[72,0,8.47,.1,0],[72,.1,1.69,0,100],[72,0,8.47,0,100]];
for(const [k,label,lo,hi,step] of specs){
  const row=document.createElement('label');row.className='field';
  row.innerHTML='<span class="row"><span>'+label+'</span><output id="v'+k+'"></output></span><input type="range" id="'+k+'" min="'+lo+'" max="'+hi+'" step="'+step+'">';
  by('controls').append(row);by(k).oninput=()=>{by('scenario').selectedIndex=5;simulate()};
}
function choose(){
  const a=presets[by('scenario').selectedIndex];if(a){specs.forEach(([k],i)=>by(k).value=a[i]);by('useRef').checked=true;}
  simulate();
}
by('scenario').onchange=choose;by('useRef').onchange=simulate;
function clamp(x,a,b){return Math.min(b,Math.max(a,x))}
let seed=8131;function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return (seed+.5)/4294967296}
function noise(){return Math.sqrt(-2*Math.log(rand()))*Math.cos(2*Math.PI*rand())}
function channel(na){
  // Bilinear RC model including the 600 kohm bias source and C6 return.
  const mid=.88+na*.0006,zero=na*.047;
  function rc(tau,initial){
    const b=1/(1+2*256*tau);
    let last=initial,y=initial;
    return x=>{y+=(x+last-2*y)*b;last=x;return y};
  }
  const kl=rc(.03196,0),kh=rc(.2/(1/2.2+1/4.7),clamp(mid+zero,.01,2.19)),
        kg=rc(.033,mid),ko=rc(.033,mid),ki=rc(.6,0),kref=rc(.6,mid);
  return m=>{
    const l=clamp(mid+zero-kl(zero*m),.01,2.19);
    const hp=l-kh(l);
    const g=clamp(kg(mid-hp*100/2.2),.01,2.19);
    const y=ko(g);
    const ripple=ki(-na*.0006*m+hp*.6/4.7)+.1*(y-kref(y));
    return [clamp(l+ripple,.01,2.19),clamp(y+ripple,.01,2.19)];
  };
}
function loaded(samples){
  capture=samples;by('clearCapture').hidden=!samples;
  by('scenario').disabled=!!samples;
  for(const [k] of specs)by(k).disabled=!!samples;
  text('captureStatus',samples?'Loaded 960 frames. Input sliders are disabled.':'');
  if(!samples)by('recording').value='';
  simulate();
}
by('clearCapture').onclick=()=>loaded(null);
by('recording').onchange=async()=>{
  const file=by('recording').files[0];if(!file)return;
  try{
    if(file.size!==7680)throw new Error('wrong length');
    const view=new DataView(await file.arrayBuffer());
    const samples=Array.from({length:960},(_,j)=>[0,1,2,3].map(k=>view.getInt16(8*j+2*k,true)));
    if(samples.some(a=>a.some(v=>v< -128||v>4224)))throw new Error('outside ADC range');
    loaded(samples);
  }catch(e){loaded(null);text('captureStatus','File rejected. Expected 960 sets of four 12-bit readings. Showing synthetic data.')}
};
function simulate(){
  const [trueRate,contrast,dc,shadow,common]=specs.map(([k,label,lo,hi,step,places,unit])=>{
    const v=+by(k).value;text('v'+k,v.toFixed(places)+' '+unit);return v;
  });
  const target=channel(dc),ambient=channel(dc),on=by('useRef').checked;
  ep.ep_reset(on?0:1);seed=8131;result=[];
  for(let j=0;j<30*256;j++){
    let t=j/256,drift=shadow*.01*Math.sin(2*Math.PI*1.4*t+.35);
    let a=target(drift+contrast*.01*Math.sin(2*Math.PI*t*trueRate/60)),b=ambient(drift*common*.01);
    if(j%8)continue;
    let adc=a.concat(b).map((v,k)=>{
      let ripple=Math.sin(2*Math.PI*120*t+.3*k)*dc/8.47*(k%2?.000067:.00082);
      return clamp(Math.round((v+ripple+(k%2?.000632:.00060)*noise())*4096/2.4),0,4095);
    });
    if(capture)adc=capture[j/8];
    let out=ep.ep_feed(...adc)>>>0;
    result.push([t,...adc,out&1,(out>>>8)&255,(out>>>16)&255,out>>>24,ep.ep_membrane()]);
  }
  let end=result.at(-1),f=end[6],rate=end[7];
  let state=f===1?'Reporting':(f&4)?'Light outside limits':(f&8)?'Excess variation':(f&16)?'Clipped input':(f&64)?'Settling':'Inconsistent intervals';
  text('status',state+' · '+result.slice(-320).filter(d=>d[5]).length+' events in 10 s');
  text('rate',rate?rate+' bpm':'— bpm');
  text('lightoutput',(capture?'Bench capture · ':(dc*contrast*10).toFixed(2)+' pA peak · ')+(end[1]*2.4/4096).toFixed(3)+' V on LIGHT');
  text('packet',Array.from({length:13},(_,i)=>ep.ep_packet(i).toString(16).padStart(2,'0')).join(' '));
  const wrong=!capture&&!!rate&&(!contrast||Math.abs(rate-trueRate)>5);
  let explanation=wrong?'False estimate. The generator contains '+(contrast?'a '+trueRate+' bpm pulse':'no pulse')+'. A local shadow can look periodic enough to trigger the detector.':
   !rate?((f&4)?'The input falls outside the allowed light window. The detector withholds its estimate.':'No report at the end of this trial. The display suppresses estimates during unstable or weak input.'):
   'The generated pulse is '+trueRate+' bpm. '+(shadow>0?(on?'The reference neuron inhibits changes shared by both heads.':'Reference inhibition is disabled.'):'Try “Local shadow only” to see a false pulse without an optical heartbeat.');
  if(capture)explanation='Bench capture. Reference rate unknown. Compare the report with your independently logged source frequency.';
  text('reason',explanation);by('reason').className='hint'+(wrong?' warn':'');
  drawSignal();
}
function canvas(name){
  const c=by(name),w=c.clientWidth,h=c.clientHeight,d=Math.min(3,devicePixelRatio||1);
  c.width=w*d;c.height=h*d;const g=c.getContext('2d');g.scale(d,d);
  g.font='12px system-ui';g.lineWidth=1;g.lineJoin='round';g.lineCap='round';
  const line=(points,color,l=1)=>{g.strokeStyle=color;g.lineWidth=l;g.beginPath();for(const [x,y] of points)g.lineTo(x,y);g.stroke()};
  const label=(s,x,y,anchor='left',color='#c2d4d8')=>{g.fillStyle=color;g.textAlign=anchor;g.fillText(s,x,y)};
  return {w,h,line,label,g};
}
function drawSignal(){
  let {w,h,line,label}=canvas('signalTrace'),a=result.slice(-320),left=9,right=w-9,wide=right-left;
  let mid=h*.42;let center=k=>a.reduce((v,d)=>v+d[k],0)/a.length;
  const br=center(2),ba=center(4);
  let mV=(row,k)=>.5859375*(row[k]-(k===2?br:ba));
  let amp=Math.max(5,Math.ceil(Math.max(...a.flatMap(d=>[Math.abs(mV(d,2)),Math.abs(mV(d,4))]))/5)*5);
  label('AC voltage',left,14);label('±'+amp+' mV',right,14,'right');
  for(let j=0;j<=10;j++){
    let x=left+wide*j/10;line([[x,27],[x,h-26]],'#2a4853');
    if(j%2===0)label((20+j)+(j===10?' s':''),x,h-5,j===0?'left':j===10?'right':'center');
  }
  line([[left,mid],[right,mid]],'#53717b');
  for(let k of [4,2])line(a.map((d,i)=>[left+wide*i/320,mid-mV(d,k)*h*.29/amp]),k===4?'#ffc079':'#78e3c7',k===4?1.6:2.1);
  let y=h*.797;line([[left,y],[right,y]],'#53717b');
  a.forEach((d,i)=>{if(d[5]){let x=left+wide*i/320;line([[x,y-3],[x,h-27]],'#f2f9f9',2.2)}});
}
by('saveCsv').onclick=()=>{
  let csv=['s,LT,PT,LR,PR,event,flags,bpm,quality,membrane',...result.map(row=>row.join(','))].join('\n');
  let link=document.createElement('a');link.download=capture?'earpulse-bench.csv':'earpulse-synthetic.csv';link.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
const fit=(p,r)=>p[variant]>0 ? 'Fit '+p[variant]+' per system':r.startsWith('J')||r.startsWith('TP')?'Bare pad group':'Omit in this build';
function setBoard(n){
  board=n;side=0;focus=({Eye:'U1',Link:'R7',Loop:'J1',Sun:'U1'})[n];
  if(n==='Loop')variant='nfc';if(n==='Sun')variant='pv';map();
}
all('#boardSelect button').forEach(b=>b.onclick=()=>setBoard(b.textContent));
all('#assemblySelect button').forEach((b,i)=>b.onclick=()=>{
  variant=i?'pv':'nfc';if(board==='Sun'&&!i||board==='Loop'&&i)setBoard(i?'Sun':'Loop');else map();
});
by('refs').onchange=()=>{focus=by('refs').value;side=data.boards[board].parts[focus].side;map()};
by('flip').onclick=()=>{side=1-side;focus=Object.keys(data.boards[board].parts).find(k=>data.boards[board].parts[k].side===side)||focus;map()};
function map(){
  all('#boardSelect button').forEach(b=>mark(b,b.textContent===board));
  all('#assemblySelect button').forEach((b,i)=>mark(b,variant===(i?'pv':'nfc')));
  const b=data.boards[board],p=b.parts[focus],W=b.w,H=b.h,X=x=>side?W-x:x;
  const value=p=>variant==='pv'?p.solar:p.value;
  const a=Object.entries(b.parts).sort(([x],[y])=>x.localeCompare(y,'en',{numeric:true}));
  by('refs').replaceChildren(...a.map(([r,q])=>new Option(r+'   ·   '+value(q),r,false,r===focus)));
  text('boardInfo',board+' · '+W+' × '+H+' mm · '+b.thick+' mm thick · '+(board==='Link'?4:2)+' layers · '+(side?'Rear view, flipped horizontally':'Front view'));
  text('flip',side?'Show front':'Show rear');
  text('detailTitle',focus+' · '+value(p));text('fit',fit(p,focus)+'  /  '+(p.side?'rear':'front'));
  text('details',p.foot+(p.spec?' · '+p.spec:''));
  by('pinRows').innerHTML=p.pads.map(([i,n])=>'<tr><td>'+i+'</td><td>'+(p.pins[i-1]==='~'?'—':p.pins[i-1])+'</td><td>'+(n||'NC')+'</td></tr>').join('');
  text('assemblyNote',({
    Eye:'Build two identical boards. The photodiode is on the rear. Its cathode faces the board top.',
    Link:variant==='pv'?'Solar only. Fit R5 and 2.49 MΩ at R7. Omit U1, R3, R4, R6, C5–C7 and D1.':'NFC only. Fit R6 and 1.87 MΩ at R7. Omit R5 and leave C7 open until tuning.',
    Sun:'Check the voltage on each storage cell using J2 pin 2 as the midpoint. Never connect a battery.',
    Loop:'Both terminals are on the rear. DC continuity through the nine-turn winding is expected.'
  })[board]);
  by('pcb').href='hardware/'+board+'/'+board+'.kicad_pcb';
  by('sheet').href='docs/sheets/'+board+'.svg';by('parts').href='hardware/review/assembly/'+variant.toUpperCase()+'/BOM.csv';
  const svg=by('xy');svg.setAttribute('viewBox',[-.25,-.25,W+.5,H+.5].join(' '));
  svg.style.aspectRatio=(W+.5)+'/'+(H+.5);svg.style.width='100%';
  let html='<rect width="'+W+'" height="'+H+'" rx=".13" fill="#164c49" stroke="#98cfc1" stroke-width=".06"/>';
  if(board==='Link')html+='<rect width="27" height="4.14" fill="#456456"/><text x="13.5" y="2.3" text-anchor="middle" font-size=".9" fill="#eff7ed">ANTENNA CLEARANCE</text>';
  for(let [n,z,x,y,xx,yy,w] of b.wires)if(z===side){
    html+='<line stroke="'+(board==='Loop'?'#dfa96c':'#649d85')+'" stroke-linecap="round" stroke-width="'+w+'" x1="'+X(x)+'" y1="'+y+'" x2="'+X(xx)+'" y2="'+yy+'"/>';
  }
  for(let [n,x,y] of b.vias)html+='<circle cx="'+X(x)+'" cy="'+y+'" r=".185" stroke="#93a696" stroke-width=".13" fill="#152c32"/>';
  let shown=0;
  for(let [r,q] of a){
    if(q.side!==side)continue;
    shown++;
    const [l,t,u,g]=q.bounds,left=X(side?u:l),marked=r===focus;
    const omit=!q[variant]&&!r.startsWith('J')&&!r.startsWith('TP');
    html+='<g data-ref="'+r+'"><rect class="frame" x="'+left+'" y="'+t+'" width="'+(u-l)+'" height="'+(g-t)+'" rx=".06" stroke="'+(marked?'#ffb567':omit?'#cba69c':'#a7cec7')+'" stroke-width="'+(marked?.15:.045)+'" fill="'+(marked?'#8f391b':omit?'#4a524e':'#102b36')+'" '+(omit?'stroke-dasharray=".18 .12"':'')+'/>';
    for(let [i,n,x,y,w,h] of q.pads){
      html+='<rect fill="#90baa9" opacity=".54" x="'+(X(x)-w/2)+'" y="'+(y-h/2)+'" width="'+w+'" height="'+h+'"/>';
      if(i===1)html+='<circle cx="'+(X(x)-w*.27)+'" cy="'+(y-h*.24)+'" r=".125" fill="#ffd174"/>';
    }
    let sz=Math.min(.85,Math.max(.46,(u-l)/(r.length*.79)),(g-t)*.8);
    html+='<text text-anchor="middle" dominant-baseline="central" x="'+X((u+l)/2)+'" y="'+((t+g)/2)+'" fill="#fff" style="font:bold '+sz+'px system-ui;paint-order:stroke;stroke:#112e38;stroke-width:.12">'+r+'</text></g>';
  }
  if(!shown)html+='<text x="'+W/2+'" y="'+H/2+'" text-anchor="middle" font-size=".85" fill="#cbe4df">'+(board==='Loop'?'9 turns · pads on rear':'No components on this face')+'</text>';
  svg.innerHTML=html;
  all('#xy g[data-ref]').forEach(g=>g.onclick=()=>{focus=g.dataset.ref;map()});
}
const tests=[
 ['3.3V_500uA','3.3 V · 0.5 mA','Starts at 1.58 s in this nominal case. A higher diode drop and a high threshold can still prevent startup.'],
 ['3.0V_500uA','3.0 V · 0.5 mA','Voltage is too low to cross the enable threshold. Increasing capacitance alone cannot fix this.'],
 ['3.3V_100uA','3.3 V · 0.1 mA','The load outruns the source. Repeated brownouts restart the settling period.'],
 ['4.0V_500uA','4.0 V · 0.5 mA','This source also sustained the modeled higher load with a 0.32 V diode drop.'],
 ['gap','3.3 V · field gap','A 750 ms field interruption at 13 s drops VIN below the stop level. A complete cold restart follows.']
];
by('source').replaceChildren(...tests.map(a=>new Option(a[1],a[0])));
function drawPower(){
  const [id,,msg]=tests[by('source').selectedIndex],v=data.traces[id];text('sourceDescription',msg);
  const {w,h,line,label}=canvas('powerTrace'),X=t=>33+(w-46)*t/24,Y=v=>h-27-(h-44)*v/4;
  for(let j=0;j<=4;j++){line([[X(0),Y(j)],[X(24),Y(j)]],'#335663');label(j+' V',X(0)-7,Y(j)+4,'right')}
  for(let j=0;j<=24;j+=6)label(j+' s',X(j),h-5,j===24?'right':'center');
  for(let val of [2.915,2.444])line([[X(0),Y(val)],[X(24),Y(val)]],val>2.5?'#ffc079':'#e79984',1.2);
  line(v.map((val,i)=>[X(data.traces.time_s[i]),Y(val)]),'#78e3c7',2.2);
  const eta=+by('eta').value;let high=by('high').checked;
  text('etaLabel',eta+'%');
  text('solarResult','At 3.6 V, allow '+((high?463.823:253.615)/eta/10).toFixed(3)+' mW at the panel. About '+(high?'12.5':'22.9')+' min of stored energy from full charge to shutdown. Cold start is separate.');
  let [L,c,f]=['coil','trim','peak'].map(k=>by(k).valueAsNumber);
  let valid=['coil','trim','peak'].every(k=>Number.isFinite(by(k).valueAsNumber)&&by(k).checkValidity());
  let cap=mhz=>1e12/((2*Math.PI*mhz*1e6)**2*L*1e-6),proposed=c+cap(13.56)-cap(f);
  text('trimOut',!valid?'Check values':proposed<0?'Reduce inductance or stray capacitance':proposed.toFixed(2)+' pF');
}
for(let k of ['source','eta','high','coil','trim','peak'])by(k).oninput=drawPower;
window.addEventListener('resize',()=>{if(page==='pulse')drawSignal();if(page==='power')drawPower()});
choose();
// Mechanical build tab. Keep its variant in sync with the PCB map.
let view=0;
const types=[
  ['tagNfc','Tag_NFC','NFC-V reader power','50.1 × 98.3 × 19.5 mm',
   'The coil powers the controller during a close read. Leave the reader aligned for charging, six seconds of settling and at least three consistent intervals.',
   [['Tissue','Eye J1 → Link J1'],['Reference','Eye J1 → Link J2'],['Loop','Rear J1 → Link J4'],['Link','Fit R6 and 1.87 MΩ at R7. Omit R5 and C7.'],['Fixture','5 mm spacer, NFC carrier and NFC backplate.']],
   'Use a configured ST25DV04KC and tune the assembled coil. Weak fields can reset this build.'],
  ['tagPv','Tag_PV','Solar power and BLE','67.8 × 91.0 × 19.5 mm',
   'The panel charges two series supercapacitors. The controller broadcasts a public estimate about every two seconds while the reservoir can sustain it.',
   [['Optics','Eye T → Link J1. Eye A → Link J2.'],['Panel','Sun J1 · PV+, GND'],['Cells','Sun J2 · GND, midpoint, stack+'],['Power','Sun J3 → Link J5'],['Link','Fit R5 and 2.49 MΩ at R7. Omit U1, R3, R4, R6, C5–C7 and D1.'],['Fixture','5 mm spacer, solar and storage trays, PV backplate.']],
   'Match the cells and monitor each voltage. Keep each below 2.5 V. No battery input.'],
  ['exploded','Clip_5mm','Two optical paths','41.2 × 28 mm at the jaws',
   'Light enters the round opening and passes through the inert sample. The square filter attenuates the reference so the two channels receive similar average light.',
   [['Orientation','Both rear photodiodes face the light.'],['Filter','Start with 8 × 8 mm OD 2 film, then match DC.'],['Gap','Choose one 3, 5 or 8 mm spacer.'],['Head pins','1 supply · 2 LIGHT · 3 PPG · 4 GND'],['Lids','Two pieces. Leave the cable exits clear.']],
   'Use nylon M2 hardware. The spacer sets separation. This geometry has no calibrated clamping force.']
];
function renderKit(){
  let [key,step,title,dims,description,links,note]=types[view];
  all('#type button').forEach((b,i)=>mark(b,i===view));
  by('tagview').src=data[key];by('tagview').alt=title+' assembly';
  by('cad').href='mechanical/assemblies/'+step+'.step';
  text('module',title);text('envelope',dims);text('use',description);text('buildNote',note);
  by('links').innerHTML=links.map(([p,v])=>'<tr><td>'+p+'</td><td>'+v+'</td></tr>').join('');
}
all('#type button').forEach((b,i)=>b.onclick=()=>{
  view=i;
  if(i!==2){variant=i?'pv':'nfc';if((i&&board==='Loop')||(!i&&board==='Sun')){board='Eye';side=0;focus='U1'}}
  renderKit();
});
