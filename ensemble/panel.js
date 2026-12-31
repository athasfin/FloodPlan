const ensemble=__ENSEMBLE__;
const measures=['Cumulative oil','Produced water','Oil rate','Field pressure','Max injector BHP','Oil recovery','Interval water cut'];
const units=['rm³','rm³','rm³/day','bar','bar','%','%'];
opts('forecastMetric',measures.map((_,i)=>i),i=>measures[i]+' · '+units[i]);
$('trace').innerHTML='<option value="-1">No individual case</option>'+ensemble.members.map((_,i)=>'<option value="'+i+'">Case '+i+'</option>').join('');

function targetChance(){
 const raw=$('targetOil').value, t=+$('forecastDay').value;
 if(raw===''||!Number.isFinite(+raw)||+raw<0){
   $('chance').textContent='Enter a nonnegative target.'; return;
 }
 let hits=0, draws=0;
 ensemble.members.forEach((series,i)=>{
   if(series[t][0]>=+raw){ hits++; draws+=ensemble.counts[i] }
 });
 $('chance').textContent='By day '+num(30*(t+1))+', '+hits+' of 100 cases reach the target. Monte Carlo estimate: '+num(100*draws/ensemble.summary.draws,2)+'%.';
}

function plotForecast(){
 const j=+$('forecastMetric').value, t=+$('forecastDay').value, id=+$('trace').value;
 const mc=$('forecastMode').value==='mc', curves=mc?ensemble.mc:ensemble.exact;
 const chosen=id>=0?ensemble.members[id]:null;
 const vals=curves.map(c=>c[t][j]), decimals=j<2?0:2;
 const lines=curves.map(c=>c.map(r=>r[j]));
 if(chosen)lines.push(chosen.map(r=>r[j]));
 const low=Math.min(...lines.flat()), high=Math.max(...lines.flat());
 const pad=Math.max((high-low)*.06,.01), min=Math.max(0,low-pad), max=high+pad;
 const x=i=>78+535*i/119, y=v=>226-202*(v-min)/(max-min);
 const points=line=>line.map((v,i)=>x(i).toFixed(2)+','+y(v).toFixed(2));
 let svg='';
 for(let i=0;i<5;i++){
   const v=min+(max-min)*i/4;
   svg+='<path stroke="#31415b" d="M78 '+y(v)+'h535"/><text x="70" y="'+(y(v)+5)+'" text-anchor="end">'+num(v,j<2?0:1)+'</text>';
 }
 for(const i of [0,29,59,89,119])svg+='<text x="'+x(i)+'" y="252" text-anchor="middle">'+num((i+1)*30)+'</text>';
 svg+='<polygon fill="#a796ff" fill-opacity=".3" points="'+points(lines[0]).concat(points(lines[2]).reverse()).join(' ')+'"/>';
 lines.forEach((line,i)=>{
   const color=['#b3a4ff','#59e8db','#b3a4ff','#ffbd79'][i];
   svg+='<polyline fill="none" stroke="'+color+'" stroke-width="'+[1.4,3.2,1.4,2.5][i]+'" '+(i===3?'stroke-dasharray="5 4"':'')+' points="'+points(line).join(' ')+'"/>';
 });
 svg+='<path stroke="#c8daef" stroke-dasharray="4 4" d="M'+x(t)+' 16V226"/><circle cx="'+x(t)+'" cy="'+y(vals[1])+'" r="5" fill="#59e8db" stroke="#091525"/>';
 $('fan').innerHTML='<svg viewBox="0 0 650 272" role="img" aria-label="'+measures[j]+' by day, P90 to P10 with median" font-size="16" fill="#adc1dc">'+svg+'</svg>';
 $('forecastTime').textContent='Day '+num(30*(t+1))+' of 3,600';
 $('forecastUnit').textContent=measures[j]+' · '+units[j]+' · '+(mc?'Monte Carlo':'All cases');
 const names=['P90 · Low','P50 · Median','P10 · High'];
 if(chosen){names.push('Case '+id);vals.push(chosen[t][j])}
 $('quantiles').innerHTML=names.map((label,i)=>'<div class="entry"><span>'+label+'</span><b style="color:'+['#cfc5ff','#59e8db','#cfc5ff','#ffbd79'][i]+'">'+num(vals[i],decimals)+'</b></div>').join('');
 const v=ensemble.members.map(s=>s[t][j]), a=Math.min(...v), b=Math.max(...v);
 const bins=Array(18).fill(0);
 v.forEach((p,i)=>{bins[b===a?9:Math.min(17,Math.floor(18*(p-a)/(b-a)))]+=mc?ensemble.counts[i]:1});
 const tallest=Math.max(...bins);
 $('distribution').innerHTML='<svg viewBox="0 0 340 99" role="img" aria-label="Relative frequencies at the selected day" font-size="12" fill="#adc1dc">'+bins.map((count,i)=>{
   const h=62*count/tallest;
   return '<rect x="'+(i*19)+'" y="'+(73-h)+'" width="16" height="'+h+'" fill="#829eed" rx="2"><title>'+num(count)+(mc?' draws':' cases')+'</title></rect>';
 }).join('')+'<text y="95">'+num(a,decimals)+'</text><text x="340" y="95" text-anchor="end">'+num(b,decimals)+'</text></svg>';
 $('spread').textContent='P10 − P90 spread of '+num(vals[2]-vals[0],decimals)+' '+(units[j]==='%'?'percentage points':units[j])+'.';
 targetChance();
}
$('forecastDay').oninput=plotForecast;
$('targetOil').oninput=targetChance;
for(const name of ['forecastMetric','forecastMode','trace'])$(name).onchange=plotForecast;
$('saveForecast').onclick=()=>{
 const rows=['day,metric,p90,p50,p10,mc_p90,mc_p50,mc_p10'];
 for(let t=0;t<120;t++)ensemble.fields.forEach((metric,j)=>{
   rows.push([(t+1)*30,metric,...ensemble.exact.concat(ensemble.mc).map(series=>series[t][j].toFixed(6))].join(','));
 });
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([rows.join('\n')+'\n'],{type:'text/csv'}));
 link.download='FloodPlan_Egg_forecasts.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
$('mcCheck').textContent='At day 3,600 the largest difference between the two cumulative oil distributions is '+num(100*ensemble.summary.mc_endpoint_cdf_max_error,3)+' percentage points. This checks sampling accuracy within the synthetic ensemble. Field forecast accuracy remains unknown.';
function resetForecast(){
 $('forecastDay').value=119;$('forecastMetric').value=0;$('forecastMode').value='exact';
 $('trace').value=-1;$('targetOil').value=500000;plotForecast();
}
