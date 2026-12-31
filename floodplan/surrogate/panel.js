const ml=__ML_DATA__;
const mlIds=Object.keys(ml.cases).map(Number);
opts('mlId',mlIds,v=>'Egg '+v);
opts('mlDay',[0,1,2,3],i=>num(ml.dates[i]));
function mlSummary(){
 const s=ml.scores.surrogate;
 $('mlStats').innerHTML=[['Final oil · mean absolute % error',num(s.final_mape_pct,3)+'%'],['Final oil · R²',num(s.final_r2,3)],['Pressure · mean absolute error',num(s.pressure_mae_bar,3)+' bar'],['Median speedup',num(ml.timings.median_speedup,1)+'×']].map(([label,v])=>'<div><small>'+label+'</small><b>'+v+'</b></div>').join('');
 $('mlScores').innerHTML=[['oil_mae_rm3','Cumulative oil · rm³',0],['final_mae_rm3','Final oil · rm³',0],['pressure_mae_bar','Mean pressure · bar',3],['breakthrough_mae_days','Water breakthrough · days',1],['sw_mae','Cell water saturation · fraction',4],['cell_pressure_mae_bar','Cell pressure · bar',3]].map(([key,name,n])=>'<tr><td>'+name+'</td>'+['train_mean','proxy','surrogate'].map(m=>'<td>'+num(ml.scores[m][key],n)+'</td>').join('')+'</tr>').join('');
 $('mlSpeed').textContent='Median of three paired speed ratios on GitHub runners, including the reduced flow calculation. The full solve took a median of '+num(ml.timings.full_s,1)+' seconds and the hybrid took '+num(ml.timings.hybrid_s,2)+' seconds. Timing excludes file access, compilation and model loading.';
}
function mlMap(node,str,offset){
 const ctx=node.getContext('2d'),frame=ctx.createImageData(60,60);
 const rgb=[[34,34,96],[54,84,161],[29,161,172],[98,224,175],[255,229,119]];
 for(let i=0;i<3600;i++){
   const v=str.charCodeAt(offset+i);
   if(v===255)continue;
   const x=4*v/254,k=Math.min(3,Math.floor(x));
   for(let j=0;j<3;j++)frame.data[4*i+j]=rgb[k][j]+(x-k)*(rgb[k+1][j]-rgb[k][j]);
   frame.data[4*i+3]=255;
 }
 ctx.putImageData(frame,0,0);
}
function showML(){
 const id=$('mlId').value,k=+$('mlDay').value,m=+$('mlMetric').value,f=+$('mlField').value;
 const data=ml.cases[id],t=ml.dates[k]/30-1, series=data.series;
 const lines=[0,1,2].map(j=>series.map(r=>r[m+j]));
 const min=m?Math.floor(Math.min(...lines.flat())):0, max=m?Math.ceil(Math.max(...lines.flat())):550000;
 const x=i=>72+i*495/119, y=v=>202-184*(v-min)/(max-min);
 let svg='';
 for(let i=0;i<=4;i++){
   const v=min+(max-min)*i/4;
   svg+='<path d="M72 '+y(v)+'h495" stroke="#31415b"/><text text-anchor="end" x="66" y="'+(y(v)+5)+'">'+(m?num(v,1):num(v/1000,1)+'k')+'</text>';
 }
 for(const i of [0,29,59,89,119])svg+='<text x="'+x(i)+'" y="226" text-anchor="middle">'+num((i+1)*30)+'</text>';
 for(const j of [2,0,1]){
   const points=lines[j].map((v,i)=>x(i).toFixed(1)+','+y(v).toFixed(2)).join(' ');
   svg+='<polyline points="'+points+'" stroke="'+['#59e8db','#c8b8ff','#ffbd79'][j]+'" stroke-width="'+[4,2.8,2.2][j]+'" stroke-dasharray="'+['none','7 5','2 4'][j]+'" fill="none"/>';
 }
 svg+='<path stroke="#c8daef" stroke-dasharray="3 4" d="M'+x(t)+' 14V202"/>';
 $('mlChart').innerHTML='<svg viewBox="0 0 600 240" role="img" aria-label="Three forecasts by day" font-size="15" fill="#adc1dc">'+svg+'</svg>';
 const unit=m?' bar':' rm³';
 $('mlValues').innerHTML=[['Full simulator',lines[0][t]],['Hybrid ML',lines[1][t]],['Reduced physics',lines[2][t]],['ML minus full',lines[1][t]-lines[0][t]]].map(([label,v])=>'<div class="entry"><span>'+label+'</span><b>'+num(v,m?3:0)+unit+'</b></div>').join('');
 const [lo,hi,image]=ml.frames[id][k][f], str=atob(image);
 mlMap($('mlRef'),str,0);mlMap($('mlPred'),str,3600);
 $('mlScale').innerHTML='<span>'+num(lo,2)+'</span><div style="flex:1;height:7px;background:linear-gradient(90deg,#222260,#3654a1,#1da1ac,#62e0af,#ffe577)"></div><span>'+num(hi,2)+(f?' bar':' Sw')+'</span>';
 $('mlSpatial').textContent='Day '+num(ml.dates[k])+' · Mean absolute error across all seven layers is '+num(data.spatial[k][f]*(f?1:100),f?3:2)+(f?' bar.':' saturation percentage points.');
 const width=ml.scores.interval_half_width_rm3, end=data.series[119];
 $('mlInterval').textContent='The nominal 90% interval covered '+ml.scores.covered+' of 20 final oil totals ('+num(ml.scores.covered*5)+'%). Egg '+id+' finished '+(Math.abs(end[1]-end[0])<=width?'inside':'outside')+' its interval of '+num(end[1]-width)+' to '+num(end[1]+width)+' rm³. Treat the interval as experimental.';
}
for(const key of ['mlId','mlDay','mlMetric','mlField'])$(key).onchange=showML;
function resetML(){
 $('mlId').value=mlIds[0];$('mlDay').value=1;$('mlMetric').value=0;$('mlField').value=0;showML();
}
mlSummary();
