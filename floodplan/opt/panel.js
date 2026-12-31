const ctrl=__CONTROL_DATA__, cr=ctrl.results;
const usd=v=>'$'+num(v,2)+'M';
opts('controlCase',Object.keys(ctrl.paths),v=>'Egg '+v);
opts('candidate',ctrl.ranking.map((_,i)=>i),i=>ctrl.ranking[i].slice(0,3).map(x=>num(100*x)+'%').join(' / '));
$('candidate').onchange=riskView;
function riskView(){
 const w=+$('riskWeight').value/100;
 const score=row=>(1-w)*row[3]+w*row[4];
 const best=ctrl.ranking.reduce((a,b)=>score(a)>=score(b)?a:b);
 $('riskLabel').textContent=num(100*w)+'%';
 $('controlsSchedule').innerHTML=['Days 1–720','Days 721–1,800','Days 1,801–3,600'].map((label,j)=>
   '<div class="entry" style="margin:12px 0"><span>'+label+'</span><b>'+num(best[j]*79.5,3)+' rm³/day</b></div><div style="border-radius:3px;height:7px;background:#33415a"><div style="background:var(--cyan);height:100%;width:'+best[j]*100/1.2+'%"></div></div>').join('');
 $('screenResult').textContent='Per injector · Predicted score '+usd(score(best))+' on 60 fitting geologies. Constant rate is 79.5 rm³/day each.';
 const alt=ctrl.ranking[+$('candidate').value];
 $('customScore').textContent='Compared score '+usd(score(alt))+' · '+usd(score(best)-score(alt))+' below the best. The same schedule leads at all downside weights.';
 const a=cr.base.test,b=cr.chosen.test;
 $('riskGain').textContent=usd(b[2]-a[2])+' gain at 50% downside weight';
 $('riskDetails').innerHTML=['Mean NPV','Worst fifth','Risk-adjusted NPV'].map((label,j)=>'<div class="entry"><span>'+label+'</span><b>'+usd(a[j])+' → '+usd(b[j])+'</b></div>').join('');
 $('riskCaution').textContent='The published schedule ('+cr.u.map(v=>num(v*79.5,3)).join(' / ')+') improved NPV in '+cr.wins+' of 20 paired tests. This test panel stays fixed when you move the slider.';
}
function controlView(){
 const id=$('controlCase').value, r=ctrl.paths[id], lines=[r.chosen[0],r.base[0],r.chosen[1]];
 const x=i=>50+515*i/119, y=v=>196-165*(v+20)/140;
 let svg='';
 for(const n of [-20,0,40,80,120])svg+='<path stroke="#31415b" d="M50 '+y(n)+'h515"/><text x="42" text-anchor="end" y="'+(y(n)+5)+'">'+n+'</text>';
 for(const k of [0,23,59,89,119])svg+='<text x="'+x(k)+'" y="222" text-anchor="middle">'+num(30*(k+1))+'</text>';
 lines.forEach((line,j)=>{
   svg+='<polyline stroke="'+['#59e8db','#c8b8ff','#ffbd79'][j]+'" stroke-width="'+[4,3,2][j]+'" stroke-dasharray="'+(j===2?'5 5':'none')+'" fill="none" points="'+line.map((v,i)=>x(i).toFixed(1)+','+y(v).toFixed(2)).join(' ')+'"/>';
 });
 $('controlChart').innerHTML='<svg viewBox="0 0 600 238" role="img" aria-label="Cumulative discounted cash flow by day" font-size="15" fill="#adc1dc">'+svg+'</svg>';
 $('controlValues').innerHTML=['Selected NPV','Base NPV','ML estimate'].map((label,i)=>'<div class="entry"><span>'+label+'</span><b>'+usd(lines[i][119])+'</b></div>').join('');
 const band=cr.chosen_band;
 $('controlCoverage').textContent='The nominal 90% joint band covered both full histories in '+band.paths+' of 20 tests. Half-widths were '+num(band.oil_half_width)+' rm³ of oil and '+usd(band.npv_half_width)+' in discounted cash.';
}
$('riskWeight').oninput=riskView;$('controlCase').onchange=controlView;
function resetControl(){$('candidate').value=ctrl.ranking.findIndex(row=>row.slice(0,3).every(v=>v===1));$('riskWeight').value=50;$('controlCase').value=2;riskView();controlView()}

const localScore=cr.chosen.test[2];
const rateText=r=>r.slice(0,3).map(x=>num(x*100)+'%').join(' / ');
$('neighbors').innerHTML=[[...cr.u,...cr.chosen.test],...ctrl.neighbors].map((r,i)=>
 '<div class="entry"><span>'+(i?'Alternative '+i:'Selected')+' · '+rateText(r)+'</span><b>$'+num(r[5],3)+'M</b></div>').join('');
$('gap').textContent='Lead over closest alternative · $'+num((localScore-ctrl.neighbors[0][5])*1e6,0)+
 ' in risk-adjusted NPV. Minimum paired wins across alternatives · '+Math.min(...ctrl.neighbors.map(r=>r[6]))+'/20.';
