// Run with Node.js from Software. DOM stubs exercise the script, not rendering.
const assert=require('node:assert'),fs=require('node:fs');
const html=fs.readFileSync(__dirname+'/phone/index.html','utf8');
const script=html.split('<script>')[1].split('</script>')[0];
const els={},window={},devicePixelRatio=1;
let download;
const document={
 getElementById(id){assert(html.includes('id="'+id+'"'));return els[id]??={clientWidth:320,clientHeight:173,getContext(){return new Proxy({},{get(){return ()=>{}}})}}},
 createElement(){return {click(){}}}
};
const URL={createObjectURL(blob){download=blob;return 'test'},revokeObjectURL(){}},setTimeout=()=>1;
async function test(){
 assert(+$('peak').textContent>0);
 const mph=+$('peak').textContent;$('unit').onclick();assert(+$('peak').textContent>mph);
 $('save').onclick();const f=await download.text();assert(f.includes('91,\n'));
 await $('file').onchange({target:{files:[{text:async()=>f,name:'sim.csv',size:f.length}]}});
 assert.equal($('source').textContent,'sim.csv');
 assert.equal(crc('123456789'),'cbf43926');
 const rows='0,100\n1,100\n2,100\n3,100\n4,100\n';
 pending={id:7,data:[],raw:''};let data='BEGIN 7 5\n'+rows+'END '+crc(rows)+'\n';
 for(let j=0;j<data.length;j+=4)chunk(data.slice(j,j+4));
 assert.equal($('peak').textContent,'3.6');assert($('status').textContent.includes('verified'));
 pending={id:5,data:[],raw:''};chunk('BEGIN 5 5\n'+rows+'END 00000000\n');
 assert($('status').textContent.includes('mismatch'));
 console.log('PASS   Node.js with DOM stubs | demo, unit switch, CSV round trip, split notifications, CRC-32 vector and rejection of corrupt transfer.\nNo browser rendering, mobile device or live Bluetooth test.');
}
eval(script+';('+test.toString()+')()');
