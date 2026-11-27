// The powered-screen preview uses the active glass aperture and native LCD resolution.
function musicDisplay(){
  const canvas=document.createElement('canvas');canvas.width=240;canvas.height=320;
  const ctx=canvas.getContext('2d');
  const tracks=[
    {title:'Afterglow',artist:'Meridian Lines',album:'Night Ferry',duration:246,paper:'#fa8651',ink:'#422037'},
    {title:'Open Water',artist:'Meridian Lines',album:'Night Ferry',duration:218,paper:'#8bd0cd',ink:'#143b49'},
    {title:'Relay',artist:'Meridian Lines',album:'Night Ferry',duration:201,paper:'#e9be65',ink:'#45323d'}
  ];
  let current=0,playing=false,elapsed=82,started=0;
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
  function text(value,x,y,px,weight,color,align='left'){
    ctx.font=weight+' '+px+'px Arial, sans-serif';ctx.fillStyle=color;ctx.textAlign=align;ctx.fillText(value,x,y);
  }
  function line(x1,y1,x2,y2,color,width=1){
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.beginPath();ctx.moveTo(x1,y1);ctx.lineTo(x2,y2);ctx.stroke();
  }
  function triangle(x,y,dx,dy){
    ctx.beginPath();ctx.moveTo(x,y-dy);ctx.lineTo(x+dx,y);ctx.lineTo(x,y+dy);ctx.closePath();ctx.fill();
  }
  const clock=s=>Math.floor(s/60)+':'+String(s%60).padStart(2,'0');
  function position(){return Math.min(tracks[current].duration,Math.floor(elapsed+(playing?(performance.now()-started)/1000:0)))}
  // Original two-ink sleeve, drawn directly at the player's display resolution.
  function sleeve(t){
    ctx.save();ctx.beginPath();ctx.rect(15,32,210,153);ctx.clip();
    ctx.fillStyle=t.paper;ctx.fillRect(15,32,210,153);
    ctx.strokeStyle=t.ink;ctx.lineWidth=1.8;
    for(let i=0;i<40;i++){
      ctx.beginPath();
      for(let x=0;x<=226;x+=2){
        const u=(x-15)/210, bump=Math.exp(-((u-.57)**2)/.055);
        const y=69+i*2.9-42*bump*Math.cos(u*4.8+i*.055)+8*Math.sin(u*5+i*.055+current);
        if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
      }
      ctx.stroke();
    }
    text('NIGHT FERRY',25,54,15,'900',t.ink);text('ML / 01',214,50,7,'700',t.ink,'right');
    ctx.restore();
  }
  function draw(){
    const t=tracks[current],sec=position();
    ctx.fillStyle='#11191c';ctx.fillRect(0,0,240,320);
    ctx.lineCap='round';line(20,12,15,17,'#d9dfd9',1.6);line(15,17,20,22,'#d9dfd9',1.6);
    text('NOW PLAYING',120,20,9,'700','#c3ccc6','center');
    ctx.strokeStyle='#b8c8be';ctx.lineWidth=1;ctx.strokeRect(205,13,16,8);ctx.fillStyle='#b8c8be';ctx.fillRect(207,15,10,4);ctx.fillRect(222,15,2,4);
    sleeve(t);
    text(t.title,15,213,24,'700','#f7f5ed');text(t.artist+'  /  '+t.album,16,231,12,'400','#aec0ba');
    const head=16+208*sec/t.duration;
    line(16,249,224,249,'#3f4d50',3);line(16,249,head,249,t.paper,3);
    ctx.fillStyle=t.paper;ctx.beginPath();ctx.arc(head,249,3.2,0,Math.PI*2);ctx.fill();
    text(clock(sec),16,264,9,'400','#b1bfb9');text('−'+clock(t.duration-sec),224,264,9,'400','#b1bfb9','right');
    ctx.fillStyle='#e1e8e0';triangle(72,291,-12,7);ctx.fillRect(58,284,2,14);triangle(168,291,12,7);ctx.fillRect(180,284,2,14);
    ctx.fillStyle='#e8eee6';ctx.beginPath();ctx.arc(120,291,18,0,2*Math.PI);ctx.fill();
    ctx.fillStyle='#152224';if(playing){ctx.fillRect(114,284,4,14);ctx.fillRect(122,284,4,14)}else triangle(116,291,12,8);
    texture.needsUpdate=true;
    const surface=document.querySelector('canvas.viewport');
    surface.dataset.track=t.title;surface.dataset.playing=String(playing);surface.dataset.elapsed=String(sec);
    surface.setAttribute('aria-label','Touchscreen 28. Now Playing: '+t.title+' by '+t.artist+'. '+(playing?'Playing':'Paused')+' at '+clock(sec)+'. Drag to orbit, scroll or pinch to zoom.');
  }
  draw();
  return {
    apply(geo,material){
      const box=geo.boundingBox,pos=geo.attributes.position, uv=new Float32Array(pos.count*2);
      for(let i=0;i<pos.count;i++){
        // Front camera looks towards +Z. Its screen-right is negative assembly X.
        uv[2*i]=(box.max.x-pos.getX(i))/(box.max.x-box.min.x);
        uv[2*i+1]=(pos.getY(i)-box.min.y)/(box.max.y-box.min.y);
      }
      geo.setAttribute('uv',new THREE.BufferAttribute(uv,2));
      material.color.setRGB(.012,.016,.018);material.emissive.setScalar(1);
      material.emissiveIntensity=.81;material.emissiveMap=texture;material.clearcoat=0;material.roughness=.65;material.flatShading=true;
    },
    tap(uv){
      const x=uv.x*240,y=(1-uv.y)*320;
      if(y>=239&&y<=269&&x>=12&&x<=228)elapsed=Math.round(tracks[current].duration*THREE.MathUtils.clamp((x-16)/208,0,1));
      else if(y>=271&&y<=313&&x>=99&&x<=141){elapsed=position();playing=!playing}
      else if(y>=271&&y<=313&&((x>=45&&x<=89)||(x>=152&&x<=195))){
        current=(current+(x>120?1:tracks.length-1))%tracks.length;elapsed=0;
      }else return false;
      started=performance.now();draw();return true;
    },
    refresh(){
      if(!playing)return false;
      if(position()>=tracks[current].duration){elapsed=tracks[current].duration;playing=false}
      draw();return true;
    }
  };
}
