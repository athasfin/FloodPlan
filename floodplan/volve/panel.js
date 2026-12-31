const volve=__VOLVE_DATA__;
const vRows=volve.rows;
opts('vMonth',vRows.map((_,i)=>i),i=>vRows[i].month);
const vLabels={oil:'Oil',water:'Produced water',injected:'Water injected',f4:'F-4',f5:'F-5',nod_oil:'Directorate oil',gas:'Gas',nod_gas:'Directorate gas',water_cut:'Water cut'};
const vColors=['#59e8db','#b1a2ff','#ffbd79'];
function drawVolve(){
 const t=+$('vMonth').value,r=vRows[t],m=$('vMetric').value;
 $('vSlider').value=t;
 const names={liquid:['oil','water','injected'],split:['f4','f5'],oil:['oil','nod_oil'],gas:['gas','nod_gas'],cut:['water_cut']}[m];
 const unit=m==='cut'?'%':' Sm³/day';
 const lines=names.map(k=>vRows.map(o=>o[k]===null?null:m==='cut'?100*o[k]:o[k]/o.days));
 const max=m==='cut'?100:Math.max(...lines.flat())*1.04;
 const x=i=>85+530*i/103,y=v=>230-v*195/max;
 let svg='';
 for(let i=0;i<=4;i++){
   const v=max*i/4;
   svg+='<path stroke="#31415b" d="M85 '+y(v)+'h530"/><text x="78" y="'+(y(v)+5)+'" text-anchor="end">'+num(v)+'</text>';
 }
 lines.forEach((line,j)=>{
   let path='',start=true;
   line.forEach((v,i)=>{
     if(v===null){start=true;return}
     path+=(start?'M':'L')+x(i).toFixed(1)+' '+y(v).toFixed(2);start=false;
   });
   svg+='<path d="'+path+'" stroke="'+vColors[j]+'" stroke-width="'+(j===0?3:2.2)+'" fill="none" stroke-dasharray="'+(j===1?'6 3':'none')+'"/>';
 });
 svg+='<path stroke="#fff" stroke-dasharray="4 3" d="M'+x(t)+' 20V230"/>';
 for(const i of [0,23,47,71,95])svg+='<text text-anchor="middle" x="'+x(i)+'" y="255">'+vRows[i].month.slice(0,4)+'</text>';
 $('vPlot').innerHTML='<svg viewBox="0 0 650 270" font-size="15" fill="#adc1dc" role="img" aria-label="Volve historical series">'+svg+'</svg>';
 $('vLegend').innerHTML=names.map((n,i)=>'<span style="color:'+vColors[i]+'">'+vLabels[n]+'</span>').join(' &nbsp; · &nbsp; ')+' &nbsp; '+unit;
 const pairs=names.map((k,j)=>[vLabels[k],lines[j][t]===null?'Missing':num(lines[j][t],1)+unit]);
 if(m==='oil'||m==='gas')pairs.push(['Monthly difference',num(r[m]-r['nod_'+m],2)+' Sm³']);
 if(m==='split'||m==='liquid')pairs.push(['Injection / liquids',r.surface_ratio===null?'Missing':num(r.surface_ratio,2)]);
 if(m!=='cut')pairs.push(['Water cut',r.water_cut===null?'Missing':pct(r.water_cut)]);
 pairs.push(['Water / oil',r.wor===null?'Missing':num(r.wor,2)]);
 $('vValues').innerHTML='<small class="eyebrow">'+r.month+'</small>'+pairs.map(([k,v])=>'<div class="entry"><span>'+k+'</span><b>'+v+'</b></div>').join('');
 $('vNote').textContent=({0:'No injection volume is reported. February is a partial production month.',1:'F-4 has a monthly zero and no numeric daily injection reading.',17:'July 2009 has the largest monthly oil gap between sources.',98:'F-5 last injected on 6 April and first produced oil on 20 April.',103:'September includes the end of production. Rates use all 30 calendar days.'})[t]||'Rates use calendar days. The surface volume ratio excludes gas and formation volume factors. It cannot measure reservoir voidage replacement.';
}
$('vErrors').innerHTML=Object.entries(volve.summary.mae).map(([k,r])=>'<tr><td>'+vLabels[k]+'</td>'+[r.persistence,r.ridge,r.production_only].map(v=>'<td>'+num(v,1)+'</td>').join('')+'</tr>').join('');
$('vMonth').onchange=drawVolve;$('vMetric').onchange=drawVolve;
$('vSlider').oninput=()=>{$('vMonth').value=$('vSlider').value;drawVolve()};
$('saveVolve').onclick=()=>{
 const fields=Object.keys(vRows[0]);
 const text=[fields.join(','),...vRows.map(row=>fields.map(k=>row[k]??'').join(','))].join('\n')+'\n';
 const link=document.createElement('a');link.href=URL.createObjectURL(new Blob([text],{type:'text/csv'}));
 link.download='FloodPlan_Volve.csv';link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
function resetVolve(){$('vMonth').value=98;$('vMetric').value='liquid';drawVolve()}
