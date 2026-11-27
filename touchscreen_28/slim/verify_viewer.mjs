// Standalone Chrome DevTools Protocol smoke test, with no Node package dependencies.
import assert from 'node:assert/strict';
import {spawn} from 'node:child_process';
import {mkdtemp,rm,writeFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {setTimeout as wait} from 'node:timers/promises';

const profile=await mkdtemp(join(tmpdir(),'portrait-viewer-'));
const exe=process.env.CHROME_BIN || (process.platform==='darwin'
  ? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome' : 'chromium');
const chrome=spawn(exe,['--headless','--remote-debugging-pipe','--enable-unsafe-swiftshader',
  '--disable-background-networking','--no-first-run','--user-data-dir='+profile],{stdio:['ignore','ignore','ignore','pipe','pipe']});
let next=0,buffer='';
const pending=new Map(),errors=[],requests=[];
const closed=new Promise(resolve=>chrome.once('close',resolve));
function send(method,params={},sessionId){
  return new Promise((resolve,reject)=>{
    const id=++next;
    pending.set(id,msg=>msg.error?reject(Error(msg.error.message)):resolve(msg.result));
    chrome.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0');
  });
}
chrome.stdio[4].setEncoding('utf8').on('data',chunk=>{
  buffer+=chunk;
  for(let end;(end=buffer.indexOf('\0'))!==-1;){
    const msg=JSON.parse(buffer.slice(0,end));buffer=buffer.slice(end+1);
    if(msg.id){pending.get(msg.id)?.(msg);pending.delete(msg.id)}
    if(msg.method==='Runtime.consoleAPICalled'&&msg.params.type==='error')errors.push(msg.params.args.map(a=>a.value||a.description).join(' '));
    if(msg.method==='Runtime.exceptionThrown')errors.push(msg.params.exceptionDetails.text);
    if(msg.method==='Network.requestWillBeSent'&&/^https?:/.test(msg.params.request.url))requests.push(msg.params.request.url);
  }
});
const timer=setTimeout(()=>{console.error('Viewer test timed out');chrome.kill();process.exitCode=1},90000);
try {
  const {targetId}=await send('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  const call=(m,p)=>send(m,p,sessionId);
  const evaluate=async expression=>{
    const result=await call('Runtime.evaluate',{expression,returnByValue:true});
    if(result.exceptionDetails)throw Error(result.exceptionDetails.exception?.description||result.exceptionDetails.text);
    return result.result.value;
  };
  await call('Runtime.enable');await call('Network.enable');
  const viewport=(width,height,mobile)=>call('Emulation.setDeviceMetricsOverride',{width,height,mobile,deviceScaleFactor:1});
  await viewport(1200,820,false);
  await call('Page.navigate',{url:new URL('preview.html',import.meta.url).href});
  for(let i=0;i<100&&!await evaluate('!!document.querySelector("#caption")?.textContent');i++)await wait(100);
  assert.equal(await evaluate("document.querySelector('#size').textContent"),'58.55 × 117 × 12.9 mm');
  assert.equal(await evaluate("document.querySelector('.fallback').hidden"),true);
  const click=selector=>evaluate('document.querySelector('+JSON.stringify(selector)+').click()');
  const pick=id=>evaluate('document.querySelector("#part").value='+JSON.stringify(id)+';document.querySelector("#part").dispatchEvent(new Event("change"))');
  const choose=mode=>click('[data-mode="'+mode+'"]');
  async function captureInterface(name){
    if(!process.env.PORTRAIT_CAPTURE_DIR)return;
    const {data}=await call('Page.captureScreenshot',{format:'png'});
    await writeFile(join(process.env.PORTRAIT_CAPTURE_DIR,'mp3-portrait-ui-'+name+'.png'),Buffer.from(data,'base64'));
  }
  await captureInterface('desktop');
  const captures=new Set();
  for(const mode of ['front','iso','inside','rear','edge','exploded','usb','card','audio']){
    await choose(mode);
    assert.equal(await evaluate("document.querySelector('[data-mode][aria-pressed=true]').dataset.mode"),mode);
    const png=await evaluate("document.querySelector('canvas').toDataURL('image/png')");
    assert(png.length>5000);captures.add(png.slice(-9000));
    if(process.env.PORTRAIT_CAPTURE_DIR)
      await writeFile(join(process.env.PORTRAIT_CAPTURE_DIR,'mp3-portrait-view-'+mode+'.png'),Buffer.from(png.split(',')[1],'base64'));
  }
  assert.equal(captures.size,9);
  await choose('card');
  assert.equal(await evaluate("document.querySelector('#layers label:nth-child(2) input').checked"),false);
  assert.equal(await evaluate("document.querySelector('#raylight').checked"),true);
  const traced=await evaluate("document.querySelector('canvas').toDataURL()");
  await click('#raylight');
  assert((await evaluate("document.querySelector('canvas').toDataURL()"))!==traced,'Ray pass must affect a visible surface');
  await click('#raylight');
  assert((await evaluate("document.querySelector('canvas').toDataURL()"))===traced,'Restoring ray lighting should reproduce the view');
  const photos=await evaluate("Object.keys(JSON.parse(document.getElementById('geometry').textContent).photos).sort()");
  assert.deepEqual(photos,['DAC_6309','J1_ribbon','J2_ribbon','SD_4682','XIAO_Plus','cell','panel']);
  await choose('inside');await pick('cell');await click('#isolate');
  assert.equal(await evaluate('document.querySelectorAll("#layers input:checked").length'),1);
  assert.equal(await evaluate("document.querySelector('#partSize').textContent"),'50 × 34 × 10 mm');
  await click('#measure');
  // Two actual picked points on the isolated, framed battery. Test mouse input and raycasting.
  const {x,y}=await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()');
  for(const dx of [-10,10])for(const type of ['mousePressed','mouseReleased'])
    await call('Input.dispatchMouseEvent',{type,x:x+dx,y,button:'left',clickCount:1});
  assert.match(await evaluate("document.querySelector('#measurement').textContent"),/^[1-9][\d.]* mm/);
  await click('#measure');await click('#restore');await click('#ghost');
  assert.equal(await evaluate("document.querySelector('#ghost').getAttribute('aria-pressed')"),'true');
  await evaluate("const slider=document.querySelector('#explode');slider.value=42;slider.dispatchEvent(new Event('input'))");
  assert.equal(await evaluate("document.querySelector('#amount').value"),'42%');
  await pick('J2_socket');await click('#fit');await click('#isolate');
  assert.match(await evaluate("document.querySelector('#partSize').textContent"),/7.1/);
  await viewport(390,800,true);await choose('inside');await wait(150);
  await captureInterface('mobile');
  assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
  assert.equal(await evaluate("document.querySelector('canvas').clientWidth<=390"),true);
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  console.log('9 views, internal card, seven photo textures, ray-lighting toggle, component isolation, CAD dimensions, surface measurement, layers, explode, ghost shell, mobile layout and offline loading passed.');
} finally {clearTimeout(timer);chrome.kill();await closed;await rm(profile,{recursive:true,force:true,retryDelay:100,maxRetries:4})}
