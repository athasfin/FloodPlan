const assert=require('assert');
const elements={};
for(const id of ['mlRef','mlPred'])elements[id]={getContext:()=>({
 createImageData:(w,h)=>({data:new Uint8ClampedArray(w*h*4)}),
 putImageData:frame=>{assert(frame.data.some(v=>v>0))}
})}
let tick=null;
const setInterval=fn=>{tick=fn;return 1};
const clearInterval=()=>{tick=null};
for(const [id,v] of Object.entries({price:300,inj:9,cost:12,discount:10,limit:350,time:36}))elements[id]={value:v,defaultValue:v,max:10000};
const document={getElementById:id=>elements[id]??={style:{}}};
const path=require('path');
const html=require('fs').readFileSync(path.join(__dirname,'FloodPlan.html'),'utf8');
const code=html.split('<script>')[1].split('</script>')[0];
const verify=`
assert.equal(selected.rate,300);assert.equal(selected.north,.4);
for(const mode of ['exact','mc'])for(let m=0;m<7;m++)for(const day of [0,49,119]){
 $('forecastMode').value=mode;$('forecastMetric').value=m;$('forecastDay').value=day;$('trace').value=54;
 plotForecast();
 for(const area of ['quantiles','distribution','fan'])assert(!/undefined|NaN|Infinity/.test($(area).innerHTML));
}
for(const m of ['liquid','split','oil','gas','cut'])for(let i=0;i<104;i++){
 $('vMetric').value=m;$('vMonth').value=i;drawVolve();
 assert(!/NaN|undefined|Infinity/.test($('vPlot').innerHTML+$('vValues').innerHTML))
}
resetVolve();console.log('104 Volve months and 5 views passed');
for(const id of Object.keys(ctrl.paths)){
 $('controlCase').value=id;controlView();
 assert(!/NaN|undefined|Infinity/.test($('controlChart').innerHTML));
}
for(const v of [0,50,100]){
 $('riskWeight').value=v;riskView();assert($('controlsSchedule').innerHTML.includes('95.400'));
}
resetControl();console.log("Control scores and all held-out NPV curves passed");
assert.equal(mlIds.length,20);
for(const id of mlIds)for(let k=0;k<4;k++)for(let f=0;f<2;f++){
 $('mlId').value=id;$('mlDay').value=k;$('mlField').value=f;$('mlMetric').value=3*f;showML();
 for(const area of ['mlChart','mlValues','mlScale'])assert(!/undefined|NaN|Infinity/.test($(area).innerHTML));
}
resetML();console.log('20 unseen cases, 4 map dates and 2 field variables passed');
resetForecast();assert($('chance').textContent.includes('72 of 100'));
console.log('100 Egg models, 7 measures, 2 estimators and target tracking passed');
assert.equal(($('kpi').innerHTML.match(/class="spark"/g)||[]).length,4);
$('play').onclick();assert.equal($('time').value,0);tick();assert.equal($('time').value,1);
$('play').onclick();assert.equal(tick,null);
$('play').onclick();for(let i=1;i<=35;i++)tick();assert.equal(tick,null);
assert.equal($('time').value,36);
$('play').onclick();reset();assert.equal(tick,null);
console.log('Playback, pause, end-of-run and reset passed');console.log($('status').innerHTML);
for(const a of D.models){
 choose(a);for (const layer of ['sw','kx','ky','ratio','phi','pv','p']){ $('layer').value=layer; for(const t of [0,18,36]){$('time').value=t;$('metric').value=['qo','wc','oil'][t/18];draw();for(const key of ['chart','map','kpi','numbers','scale','cases'])assert(!/NaN|undefined|Infinity/.test($(key).innerHTML))}}
}
$('limit').value=210;render();assert($('best').disabled);$('limit').value=500;render();$('best').onclick();assert.equal(selected.rate,500);reset();assert.equal(selected.rate,300);console.log('PASS')
for(let i=0;i<9;i++){
 $('experiment').value=i;lab();
 assert(!/NaN|undefined|Infinity/.test($('labplot').innerHTML))
}
console.log('9 diagnostics passed');
for (const rate of [300,400]) {
 $('caseRate').value=rate; compare();
 assert.equal(($('cases').innerHTML.match(/<tr/g)||[]).length,4);
 assert($('impact').textContent.includes(String(rate)))
}
assert.equal(D.models.filter(m=>m.ok).length,15);
assert.equal(Math.round(selected.margin),49528572);
assert.equal(Object.keys(validation).length,37);
for(const [key,scenario] of Object.entries(validation)){
 $('testcase').value=key;caseChanged();
 for(let field=1;field<scenario.model[0].length;field++){
  $('observable').value=field;
  for (const n of [0,scenario.model.length-1]){
   $('compareday').value=n;comparePlot();
   for (const part of ['readout','overlay','checks']) assert(!/undefined|NaN|Infinity/.test($(part).innerHTML))
  }
 }
}
choose(D.models.find(m=>m.rate===400&&m.north===.6));
assert(!selected.ok);
$('inspect').onclick();assert.equal($('testcase').value,'400_60');
$('limit').value=350.4;render();assert($('peer').textContent.includes('disagree'));
reset();console.log('37 benchmark cases, all observables, date endpoints and pressure disagreement warning passed');
console.log('35 plans × 7 maps × 3 dates, pricing, constraints and 2 rock comparisons passed');
`;
eval(code+'\n'+verify)
