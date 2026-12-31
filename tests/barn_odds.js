// Works out what perfect play returns in Barn Find, straight from the rules in barn.html. Run it after changing any odds, clue, price or rival there.
// The exact answer covers every pair of clues and every way the bidding can go. It should stay a little above zero, and careless play should lose.
const fs=require('fs');let src=fs.readFileSync(require('path').join(__dirname, '..', 'barn.html'),'utf8');
if(/const Bank/.test(src)){src=src.slice(src.indexOf('// ---- What can be under the tarp'),src.indexOf('// ---- end of rules'))}
eval(src.replace(/^const /gm,'var ').replace(/^function (\w+)/gm,'var $1 = function'));
const K=FINDS.length,tot=FINDS.reduce((t,f)=>t+f.odds,0),N=STEPS.length,G=4000;
const dist=f=>{const d=Array(N+1).fill(0);for(let j=0;j<G;j++)d[f((j+.5)/G)+1]+=1/G;return d};
const pure=FINDS.map(f=>dist(u=>rung(bossMost(f.worth,u)))),mix=pure[0].map((_,i)=>FINDS.reduce((t,f,k)=>t+f.odds/tot*pure[k][i],0));
const PB=pure.map(d=>d.map((x,i)=>x*(1-BLUFF)+mix[i]*BLUFF)),PG=FINDS.map(f=>dist(u=>rung(gusMost(f.id,u))));
const rng=(d,a,b)=>{let t=0;for(let i=Math.max(a,-1);i<=Math.min(b,N-1);i++)t+=d[i+1];return t};
// b,g: [lo,hi] of each rival's rung
function bid(w,i,b,g){let v=0;const inB=[Math.max(b[0],i+1),b[1]],outB=[b[0],Math.min(b[1],i)],inG=[Math.max(g[0],i+1),g[1]],outG=[g[0],Math.min(g[1],i)];
 for(const[B,x]of[[inB,1],[outB,0]])for(const[Q,y]of[[inG,1],[outG,0]]){ if(!x&&!y){for(let k=0;k<K;k++)v+=w[k]*rng(PB[k],...B)*rng(PG[k],...Q)*(FINDS[k].worth-STEPS[i])} else if(i+2<N)v+=Math.max(0,bid(w,i+2,B,Q))} return v}
const open=w=>Math.max(0,bid(w,0,[-1,N-1],[-1,N-1]));
const prior=FINDS.map(f=>f.odds/tot),ap=(w,c,s)=>w.map((x,k)=>x*FINDS[k][c][s]);
function looks(w,left,used){if(!left)return open(w);let best=-9;for(const c of CLUES)if(!used.includes(c)){let v=0;for(let s=0;s<3;s++)v+=looks(ap(w,c,s),left-1,[...used,c]);if(v>best)best=v}return best}
const perfect=looks(prior,LOOKS,[])-FEE;
console.log('mean worth',prior.reduce((t,p,k)=>t+p*FINDS[k].worth,0).toFixed(3),'| perfect play per lot',(perfect*100).toFixed(2)+'% of the sale size','| no looks',((open(prior)-FEE)*100).toFixed(2)+'%');
// simulated styles
function sim(pol,n=300000){let net=0,spent=0,wins=0;for(let q=0;q<n;q++){const l=newLot(),a=pol.look?pol.look():[0,3],s=a.map(c=>l.signs[c]);net-=FEE;spent+=FEE;let i=0,b=true;while(i<N&&pol.go(s,i,b,l)){const r=answer(l,i);if(!r.boss&&!r.gus){net+=FINDS[l.k].worth-STEPS[i];spent+=STEPS[i];wins++;break}b=r.boss;i+=2}}return `net ${(net/n*100).toFixed(1)}% of size, return ${((1+net/spent)*100).toFixed(1)}%, buys ${(wins/n*100).toFixed(0)}% of lots`}
{
console.log('always bid to 0.9:',sim({go:(s,i)=>STEPS[i]<=.9}));
console.log('never stop:',sim({go:()=>true}));
console.log('sum of clues:',sim({go:(s,i)=>STEPS[i]<=[.0,.2,.5,.9,2][s[0]+s[1]]}));
console.log('clues, and quit when Boss does:',sim({go:(s,i,b)=>STEPS[i]<=[0,.2,.5,1.5,6][s[0]+s[1]]&&(i==0||b)}));}
const cl={};for(let q=0;q<100000;q++){const l=newLot(),r=answer(l,0);const key=(r.boss?'B':'')+(r.gus?'G':'');cl[key]=(cl[key]||0)+1}console.log('after first bid still in',cl);
if (perfect < 0 || perfect > .1) { console.log('BAD: perfect play should return 0 to 10% of the sale size'); process.exit(1); }
