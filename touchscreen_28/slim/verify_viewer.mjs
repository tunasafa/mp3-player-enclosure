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
const chrome=spawn(exe,['--headless',...(process.env.CHROME_ANGLE?['--use-gl=angle','--use-angle='+process.env.CHROME_ANGLE]:[]),'--remote-debugging-pipe','--enable-unsafe-swiftshader',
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
    if(msg.method==='Runtime.consoleAPICalled'&&msg.params.args[0]?.value==='Path tracer:')errors.push(msg.params.args[1]?.description);
    if(msg.method==='Runtime.exceptionThrown')errors.push(msg.params.exceptionDetails.text);
    if(msg.method==='Network.requestWillBeSent'&&/^https?:/.test(msg.params.request.url))requests.push(msg.params.request.url);
  }
});
const timer=setTimeout(()=>{console.error('Viewer test timed out');chrome.kill();process.exitCode=1},300000);
try {
  const {targetId}=await send('Target.createTarget',{url:'about:blank'});
  const {sessionId}=await send('Target.attachToTarget',{targetId,flatten:true});
  const call=(m,p)=>send(m,p,sessionId);
  const evaluate=async expression=>{
    const result=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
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
  async function waitSamples(minimum){
    for(let i=0;i<500;i++){
      if(await evaluate("Number(document.querySelector('#traceStatus').dataset.samples)")>=minimum)return;
      if(!await evaluate("document.querySelector('#raylight').checked"))break;
      await wait(120);
    }
    throw Error('Trace failed to reach '+minimum+' samples. '+await evaluate("document.querySelector('#traceStatus').textContent+' '+document.querySelector('#traceStatus').title"));
  }
  const framePng=()=>evaluate("document.querySelector('canvas').toDataURL()");
  const progressHidden=()=>evaluate("document.querySelector('#traceProgress').hidden");
  assert.equal(await evaluate("document.querySelector('#raylight').checked"),false);
  await choose('inside');await wait(300);
  assert.equal(await progressHidden(),true);
  assert.equal(await evaluate("document.querySelector('#traceStatus').dataset.samples"),'0');
  await click('#raylight');
  await waitSamples(4);
  assert.equal(await evaluate("(()=>{const p=document.querySelector('#traceProgress');return !p.hidden&&p.position>0&&p.position<1&&p.getBoundingClientRect().width>0})()"),true);
  assert.doesNotMatch(await evaluate("document.querySelector('#traceStatus').textContent"),/\d/);
  assert.equal(await evaluate("(()=>{document.querySelector('[data-mode=iso]').click();return document.querySelector('#traceProgress').value})()"),0);
  await waitSamples(4);
  await captureInterface('desktop');
  const captures=new Set();
  for(const mode of ['front','iso','screen','inside','rear','edge','exploded','usb','card','audio']){
    await choose(mode);
    assert.equal(await evaluate("document.querySelector('[data-mode][aria-pressed=true]').dataset.mode"),mode);
    if(process.env.PORTRAIT_CAPTURE_DIR||['iso','inside','screen'].includes(mode))
      await waitSamples(Number(process.env.PORTRAIT_CAPTURE_SAMPLES||3));
    const png=await evaluate("document.querySelector('canvas').toDataURL('image/png')");
    assert(png.length>5000);captures.add(png.slice(-9000));
    if(process.env.PORTRAIT_CAPTURE_DIR)
      await writeFile(join(process.env.PORTRAIT_CAPTURE_DIR,'mp3-portrait-view-'+mode+'.png'),Buffer.from(png.split(',')[1],'base64'));
  }
  assert.equal(captures.size,10);
  await choose('card');
  assert.equal(await evaluate("document.querySelector('#layers label:nth-child(2) input').checked"),false);
  assert.equal(await evaluate("document.querySelector('#raylight').checked"),true);
  await waitSamples(3);
  const traced=await framePng();
  await click('#raylight');
  assert.equal(await progressHidden(),true);
  assert.equal(await evaluate("document.querySelector('#traceStatus').textContent"),'Raster preview');
  await wait(250);
  assert.equal(await evaluate("document.querySelector('#traceProgress').value"),0);
  assert((await framePng())!==traced,'Traced image must differ from raster preview');
  await click('#raylight');await waitSamples(2);
  await choose('screen');
  async function tapLCD(x,y){
    const pt=await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect(),h=Math.min(r.height,r.width*4/3)/1.125;return {x:r.x+r.width/2+('+x+'-120)*h/320,y:r.y+r.height/2+('+y+'-160)*h/320}})()');
    for(const type of ['mousePressed','mouseReleased'])
      await call('Input.dispatchMouseEvent',{type,...pt,button:'left',clickCount:1});
  }
  const state=key=>evaluate("document.querySelector('canvas').dataset."+key);
  await tapLCD(173,291);assert.equal(await state('track'),'Open Water');
  await tapLCD(120,291);assert.equal(await state('playing'),'true');
  await tapLCD(120,291);assert.equal(await state('playing'),'false');
  await tapLCD(64,291);assert.equal(await state('track'),'Afterglow');
  await tapLCD(120,249);assert.equal(await state('elapsed'),'123');
  await waitSamples(2);
  const photos=await evaluate("Object.keys(JSON.parse(document.getElementById('geometry').textContent).photos).sort()");
  assert.deepEqual(photos,['DAC_6309','J1_ribbon','J2_ribbon','SD_4682','XIAO_Plus','cell','panel']);
  await choose('inside');await pick('cell');await click('#isolate');
  assert.equal(await evaluate('document.querySelectorAll("#layers input:checked").length'),1);
  assert.equal(await evaluate("document.querySelector('#partSize').textContent"),'50 × 34 × 10 mm');
  await click('#measure');
  assert.equal(await progressHidden(),true);
  // Two actual picked points on the isolated, framed battery. Test mouse input and raycasting.
  const {x,y}=await evaluate('(()=>{const r=document.querySelector("canvas").getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()');
  for(const dx of [-10,10])for(const type of ['mousePressed','mouseReleased'])
    await call('Input.dispatchMouseEvent',{type,x:x+dx,y,button:'left',clickCount:1});
  assert.match(await evaluate("document.querySelector('#measurement').textContent"),/^[1-9][\d.]* mm/);
  await click('#measure');await click('#restore');await click('#ghost');
  assert.equal(await evaluate("document.querySelector('#ghost').getAttribute('aria-pressed')"),'true');
  await evaluate("const slider=document.querySelector('#explode');slider.value=42;slider.dispatchEvent(new Event('input'))");
  assert.equal(await evaluate("document.querySelector('#amount').value"),'42%');
  await waitSamples(2);
  await pick('J2_socket');await click('#fit');await click('#isolate');
  assert.match(await evaluate("document.querySelector('#partSize').textContent"),/7.1/);
  await viewport(390,800,true);await choose('inside');await wait(150);
  await waitSamples(2);await captureInterface('mobile');
  assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
  assert.equal(await evaluate("document.querySelector('canvas').clientWidth<=390"),true);
  // A box entirely outside the orthographic camera blocks an area light over the camera's centre.
  // A screen-depth effect has no information about this box.
  await click('#raylight');
  const optics=await evaluate('('+offCameraLighting.toString()+')()');
  assert(optics.clear>60 && optics.blocked<optics.clear*.35,JSON.stringify(optics));
  assert(optics.reflection>80 && optics.dark<optics.reflection*.15,JSON.stringify(optics));
  assert.deepEqual(errors,[]);assert.deepEqual(requests,[]);
  console.log('Off-camera shadow and mirror fixtures, centre brightness:',optics);
  console.log('Preview by default, opt-in path tracing, convergence bar, 10 views, LCD controls, photo textures, component inspection, measurement, mobile layout and offline loading passed.');
} finally {clearTimeout(timer);chrome.kill();await closed;await rm(profile,{recursive:true,force:true,retryDelay:100,maxRetries:4})}

async function offCameraLighting(){
  const T=await import('three'),{WebGLPathTracer}=await import('pathtracer');
  const renderer=new T.WebGLRenderer({preserveDrawingBuffer:true});renderer.setSize(24,24);
  const camera=new T.OrthographicCamera(-.32,.32,.32,-.32,.1,6);camera.position.set(0,0,4);camera.lookAt(0,0,0);
  const scene=new T.Scene();scene.background=new T.Color(0);
  const receiver=new T.Mesh(new T.PlaneGeometry(3,3),new T.MeshStandardMaterial({color:0xeeeeee}));
  const box=new T.Mesh(new T.BoxGeometry(.68,.70,.12),new T.MeshStandardMaterial({color:0x191919}));
  box.position.set(.90,0,1);
  const light=new T.RectAreaLight(0xffffff,180,.45,.45);
  light.position.set(1.8,0,2);light.lookAt(0,0,0);scene.add(receiver,box,light);
  const pt=new WebGLPathTracer(renderer);pt.renderDelay=0;pt.minSamples=1;pt.fadeDuration=0;
  pt.tiles.set(1,1);pt.bounces=2;pt.stableNoise=true;
  async function read(object,visible){
    object.visible=visible;pt.setScene(scene,camera);
    for(let i=0;i<400&&pt.samples<20;i++){
      pt.renderSample();await new Promise(requestAnimationFrame);
    }
    if(pt.samples<20)throw Error('Shadow fixture failed to converge');
    const gl=renderer.getContext(),pixels=new Uint8Array(4*4*4);
    gl.readPixels(10,10,4,4,gl.RGBA,gl.UNSIGNED_BYTE,pixels);
    let sum=0;for(let i=0;i<pixels.length;i+=4)sum+=pixels[i];
    return sum/16;
  }
  const clear=await read(box,false),blocked=await read(box,true);
  box.visible=false;light.visible=false;
  receiver.rotation.y=Math.PI/4;
  receiver.material=new T.MeshStandardMaterial({color:0xffffff,metalness:1,roughness:.02});
  const card=new T.Mesh(new T.PlaneGeometry(2,2),new T.MeshStandardMaterial({
    color:0x000000,emissive:0xff1804,emissiveIntensity:1.4,side:T.DoubleSide
  }));
  card.rotation.y=-Math.PI/2;card.position.x=1.6;scene.add(card);
  const dark=await read(card,false),reflection=await read(card,true);
  renderer.dispose();return {clear,blocked,dark,reflection};
}
