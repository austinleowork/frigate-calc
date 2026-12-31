// Plays Pit Stop with made-up players, using the rules in pit.html, and shows what each one gets back per chip bet.
// Their hands and reactions are guesses, so this is a sense check and not an exact edge. Run it after changing any time, payout or risk there.
const fs=require('fs');let src=fs.readFileSync(require('path').join(__dirname, '..', 'pit.html'),'utf8');if(/const Bank/.test(src))src=src.slice(src.indexOf('// ---- The rules of a pit stop'),src.indexOf('// ---- end of rules'));
eval(src.replace(/^const /gm,'var '));
const gs=()=>{let u=0;for(let i=0;i<12;i++)u+=Math.random();return u-6};
// Made-up players: how steady their thumb is, how fast they press and react, and whether they gamble on fuel to gain a place
const WHO={clumsy:{sd:.085,press:.2,react:.36,plan:1},casual:{sd:.06,press:.14,react:.3,plan:1},good:{sd:.04,press:.09,react:.25,plan:1},ace:{sd:.027,press:.06,react:.21,plan:1},'good, always full':{sd:.04,press:.09,react:.25,plan:0},'good, half a tank':{sd:.04,press:.09,react:.25,plan:2}};
function stop(R,w){const riv=rivalTimes(R);let t=0,risks=[];const goal=((R.green[0]+R.green[1])/2)**(1/1.35);
 for(let i=0;i<4;i++){t+=i?SWAP+Math.max(.01,w.press+gs()*.025):0;const full=R.full*(.9+Math.random()*.2),h=Math.max(.1,goal*full+gs()*w.sd),top=R.green[1]**(1/1.35)*full;if(h>top){t+=top+STRIP;risks.push(0)}else{t+=h;risks.push(loose(R,torque(full,h)))}}
 t+=SWAP+w.press;const base=trouble(risks);let best=[-1,1];const opts=w.plan===1?Array.from({length:15},(_,i)=>.3+i*.05):w.plan===2?[.5]:[1.01];
 for(const f of opts){const T=t+f*PUMP+w.react,ev=(1-trouble([base,dry(f)]))*R.pays[placeOf(riv,T)-1];if(ev>best[0])best=[ev,f]}
 let f=Math.max(.1,best[1]+gs()*w.sd/PUMP);if(f>BRIM){t+=SPILL;f=1}t+=f*PUMP+Math.max(.12,w.react+gs()*.04);const p=placeOf(riv,t),bad=Math.random()<trouble([base,dry(f)]);return{t,p,bad,pay:bad?0:R.pays[p-1]}}
let bad=0;for(const k in RACES)for(const n in WHO){let N=60000,s=0,tt=0,b=0,p=Array(6).fill(0);for(let i=0;i<N;i++){const x=stop(RACES[k],WHO[n]);s+=x.pay;tt+=x.t;b+=x.bad;p[x.p-1]++}const r=s/N,[lo,hi]={clumsy:k==="sunday"?[.5,.8]:[0,.6],"good, always full":k==="sunday"?[.9,1.08]:[0,1],casual:k==="sunday"?[.88,1]:[.3,.85],good:k==="sunday"?[1,1.15]:[.85,1.08],ace:[1,1.45]}[n]||[0,1];if(r<lo||r>hi){bad++;console.log('BAD: should return',lo,'to',hi)}console.log(k.padEnd(7),n.padEnd(18),'returns',(s/N*100).toFixed(1)+'%','time',(tt/N).toFixed(2),'out',(b/N*100).toFixed(0)+'%','places',p.map(x=>(x/N*100).toFixed(0)).join(' '))}
process.exit(bad?1:0);
