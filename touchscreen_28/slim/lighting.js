// These standard Three materials and UVs feed both the interactive renderer and the path tracer.
function componentMaterial(color,finish,reserve){
  const finishes={
    pla:[.43,.03],pcb:[.43,.10],steel:[.25,.85],aluminium:[.36,.77],
    gold:[.28,.83],foil:[.32,.62],glass:[.15,.02],display:[.17,0],
    flex:[.40,.20],ceramic:[.48,.08],wire:[.50,.02],polymer:[.50,.02]
  };
  const [roughness,metalness]=finishes[finish];
  const optical=finish==='glass'||finish==='display';
  const material=optical?new THREE.MeshPhysicalMaterial():new THREE.MeshStandardMaterial();
  material.color.copy(color);material.roughness=roughness;material.metalness=metalness;
  material.flatShading=finish!=='pla';material.transparent=reserve;
  material.opacity=reserve?.28:1;material.depthWrite=!reserve;
  if(optical){material.clearcoat=1;material.clearcoatRoughness=.055;material.ior=1.51}
  return material;
}

// One repeat spans eight 0.20 mm print layers. Use a roughness map so the pattern also
// changes the spread of reflected studio light on the sides of the printed case.
function plaLayers(){
  const n=128,bytes=new Uint8Array(n*n*4);
  for(let y=0;y<n;y++)for(let x=0;x<n;x++){
    const i=(y*n+x)*4,groove=Math.cos(2*Math.PI*y/16);
    bytes[i]=bytes[i+1]=bytes[i+2]=Math.round(239+12*groove+3*Math.sin(x*.62+y*.21));bytes[i+3]=255;
  }
  const texture=new THREE.DataTexture(bytes,n,n);
  texture.wrapS=texture.wrapT=THREE.RepeatWrapping;
  texture.magFilter=THREE.LinearFilter;texture.minFilter=THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps=true;texture.needsUpdate=true;
  return texture;
}
function printUV(geo){
  const pos=geo.attributes.position, uv=new Float32Array(pos.count*2);
  for(let i=0;i<pos.count;i++){
    uv[2*i]=(pos.getX(i)+pos.getY(i))/1.6;uv[2*i+1]=pos.getZ(i)/1.6;
  }
  geo.setAttribute('uv',new THREE.BufferAttribute(uv,2));
}

const photoMargin=.025;
function photoWithMargin(source){
  const image=source.image, canvas=document.createElement('canvas');
  canvas.width=image.width+Math.ceil(image.width*photoMargin*2/(1-2*photoMargin));
  canvas.height=image.height+Math.ceil(image.height*photoMargin*2/(1-2*photoMargin));
  const ctx=canvas.getContext('2d');
  ctx.fillStyle='white';ctx.fillRect(0,0,canvas.width,canvas.height);
  ctx.drawImage(image,canvas.width*photoMargin,canvas.height*photoMargin,canvas.width*(1-2*photoMargin),canvas.height*(1-2*photoMargin));
  const texture=new THREE.CanvasTexture(canvas);texture.colorSpace=THREE.SRGBColorSpace;
  texture.anisotropy=source.anisotropy;source.dispose();return texture;
}

function photographicGeometry(original,photo,tint,material){
  // Separate face vertices so an unphotographed side can sample a neutral white texel.
  const geo=original.index?original.toNonIndexed():original;
  const pos=geo.attributes.position, uvs=new Float32Array(pos.count*2), colors=new Float32Array(pos.count*4);
  const a=new THREE.Vector3(),b=new THREE.Vector3(),c=new THREE.Vector3();
  const neutral=new THREE.Color(1,1,1), delta=new THREE.Vector2();
  for(let i=0;i<pos.count;i+=3){
    a.fromBufferAttribute(pos,i);b.fromBufferAttribute(pos,i+1);c.fromBufferAttribute(pos,i+2);
    const top=b.sub(a).cross(c.sub(a)).normalize().z>.92;
    for(let j=i;j<i+3;j++){
      delta.set(pos.getX(j),pos.getY(j)).sub(photo.origin);
      const u=delta.dot(photo.right),v=1-delta.dot(photo.down);
      // The neutral margin also covers triangles crossing a photo boundary.
      uvs[j*2]=top?THREE.MathUtils.clamp(photoMargin+u*(1-2*photoMargin),.002,.998):.006;
      uvs[j*2+1]=top?THREE.MathUtils.clamp(photoMargin+v*(1-2*photoMargin),.002,.998):.006;
      (top&&u>=-.001&&u<=1.001&&v>=-.001&&v<=1.001?neutral:tint).toArray(colors,j*4);colors[j*4+3]=1;
    }
  }
  geo.setAttribute('uv',new THREE.BufferAttribute(uvs,2));geo.setAttribute('color',new THREE.BufferAttribute(colors,4));
  geo.computeBoundingBox();material.vertexColors=true;material.color.setScalar(1);material.map=photo.texture;
  return geo;
}

function studioDenoiser(){
  return new THREE.ShaderMaterial({
    depthTest:false,depthWrite:false,blending:THREE.NoBlending,premultipliedAlpha:true,
    uniforms:{radiance:{value:null},spatialSigma:{value:2},rangeSigma:{value:.12}},
    vertexShader:`
      varying vec2 vUv;
      void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}
    `,
    fragmentShader:`
      uniform sampler2D radiance;
      uniform float spatialSigma,rangeSigma;
      varying vec2 vUv;
      // Compare tones in a compressed range so bright floor and metal samples get filtered too.
      vec3 guide(vec3 rgb){rgb=max(rgb,vec3(0.0));return sqrt(rgb/(1.0+rgb));}
      void main(){
        vec2 pixel=1.0/vec2(textureSize(radiance,0));
        vec4 center=texture2D(radiance,vUv);
        if(center.a==0.0){gl_FragColor=vec4(0.0);return;}
        vec3 reference=guide(center.rgb),sum=vec3(0.0);
        float weights=0.0;
        for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){
          vec2 offset=vec2(x,y);
          vec4 neighbor=texture2D(radiance,vUv+offset*pixel);
          vec3 delta=guide(neighbor.rgb)-reference;
          float positionCost=dot(offset,offset)/(spatialSigma*spatialSigma);
          float colorCost=dot(delta,delta)/(rangeSigma*rangeSigma);
          float weight=neighbor.a*exp(-0.5*(positionCost+colorCost));
          sum+=neighbor.rgb*weight;weights+=weight;
        }
        // Average scene-linear radiance. Keep the path tracer's antialiased silhouette.
        gl_FragColor=vec4(sum/max(weights,1e-8),center.a);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
        #include <premultiplied_alpha_fragment>
      }
    `
  });
}

function createStudio(renderer,scene,camera,bounds,status,progress,control){
  const center=bounds.getCenter(new THREE.Vector3()),size=bounds.getSize(new THREE.Vector3());
  const scale=size.y;
  const env=new GradientEquirectTexture(128);
  env.topColor.setRGB(.78,.85,.94);env.bottomColor.setRGB(.36,.37,.39);
  env.exponent=1.2;env.update();
  scene.environment=env;
  // Emitters have physical extents in the same millimetre space as the CAD.
  // Keep them stationary when orbiting so their reflections travel across the glass.
  function softbox(offset,width,height,color,intensity,roll){
    const light=new THREE.RectAreaLight(color,intensity,width*scale,height*scale);
    light.position.copy(center).addScaledVector(new THREE.Vector3(...offset),scale);
    light.lookAt(center);light.rotateZ(roll);scene.add(light);
  }
  softbox([-.92,1.18,-.92],1.26,.92,0xffeddb,6,.1);
  softbox([.89,-.12,-.90],.13,1.35,0xe0ebff,2.6,-.34);
  softbox([.42,.62,1.16],1.52,.96,0xfff4e8,6.8,-.22);
  // A broad, off-axis fill reaches the dark front and side without reflecting over the LCD head-on.
  softbox([-1.10,.22,-.95],1.28,1.40,0xfffaf4,2.5,-.10);

  // The photographic floor sits outside the assembly and cannot be picked or measured.
  const floor=new THREE.Mesh(new THREE.PlaneGeometry(scale*18,scale*18),
    new THREE.MeshStandardMaterial({color:0xbfc0b5,roughness:.83}));
  floor.rotation.x=-Math.PI/2;floor.position.set(center.x,bounds.min.y-.18,center.z);scene.add(floor);
  // Conventional lights illuminate the default preview and camera movements.
  const previewLights=new THREE.Group();
  previewLights.add(new THREE.HemisphereLight(0xfff8f0,0xb4bec8,1.35));
  for(const [dir,power] of [[[-1,1,-2],1.9],[[-.6,.85,1],2.1],[[1,-1,.6],.65]]){
    const light=new THREE.DirectionalLight(0xfff8ef,power);light.position.set(...dir);previewLights.add(light);
  }
  scene.add(previewLights);

  const supported=renderer.extensions.has('EXT_color_buffer_float');
  control.checked=false;
  control.disabled=!supported;
  const maxSamples=256;
  progress.max=maxSamples;
  let tracer=null,quad=null,signature='',texturesDirty=false,timer=0,frame=0,revision=0;
  function renderPreview(){
    previewLights.visible=true;renderer.setRenderTarget(null);renderer.render(scene,camera);previewLights.visible=false;
  }
  function sceneSignature(){
    const entries=[];
    scene.traverseVisible(o=>{
      if(o.isMesh)entries.push(o.id+':'+o.matrixWorld.elements.slice(12,15).join(',')+':'+o.material.opacity);
    });
    return entries.join('|');
  }
  function begin(version,firstDisplaySample){
    if(version!==revision)return;
    try{
      if(!tracer){
        tracer=new WebGLPathTracer(renderer);tracer.bounces=4;
        tracer.textureSize.set(768,768);tracer.filterGlossyFactor=.35;
        tracer.renderToCanvas=false;tracer.renderDelay=0;tracer.stableNoise=true;
        quad=new FullScreenQuad(studioDenoiser());
      }
      // The path tracer enumerates individual lights, so switch the preview lamps off individually.
      for(const l of previewLights.children)l.visible=false;
      const next=sceneSignature();
      if(next!==signature){tracer.setScene(scene,camera);signature=next;texturesDirty=false}
      else {tracer.updateCamera();if(texturesDirty){tracer.updateMaterials();texturesDirty=false}}
      for(const l of previewLights.children)l.visible=true;
      const resolution=renderer.getDrawingBufferSize(new THREE.Vector2());
      tracer.renderScale=Math.min(1,900/resolution.x,720/resolution.y);
      tracer.tiles.set(2,2);
      let displayedSamples=0;
      function sample(){
        if(version!==revision)return;
        try{
          tracer.renderSample();
          const count=Math.floor(tracer.samples);
          // Hold the preview through the noisiest passes. Filter each new full image once.
          if(count>=firstDisplaySample && count!==displayedSamples){
            const refinement=Math.min(1,Math.sqrt(count/maxSamples));
            const uniforms=quad.material.uniforms;
            uniforms.radiance.value=tracer.target.texture;
            uniforms.spatialSigma.value=2.5-1.1*refinement;
            uniforms.rangeSigma.value=.30-.23*refinement;
            renderer.setRenderTarget(null);quad.render(renderer);
            displayedSamples=count;
          }
          status.dataset.samples=String(displayedSamples);
          progress.value=tracer.samples;
          if(count<maxSamples)frame=requestAnimationFrame(sample);
          else {progress.hidden=true;status.textContent='Render complete'}
        }catch(error){fallback(error)}
      }
      sample();
    }catch(error){fallback(error)}
  }
  function fallback(error){
    for(const l of previewLights.children)l.visible=true;
    progress.hidden=true;progress.value=0;status.dataset.samples='0';
    control.checked=false;status.title=String(error);status.textContent='GPU tracing unavailable · preview';
    console.warn('Path tracer:',error);renderPreview();
  }
  return {
    materialsChanged(){texturesDirty=true},
    draw(mode,measuring,markers,keepImage=false){
      clearTimeout(timer);cancelAnimationFrame(frame);const version=++revision;
      floor.visible=mode==='iso'&&scene.children.some(g=>g.isGroup&&g.visible&&g.children.some(m=>m.userData.partId==='tray'))&&
        !document.querySelector('#ghost[aria-pressed=true]')&&Number(document.querySelector('#explode').value)===0;
      scene.updateMatrixWorld(true);if(!keepImage||!control.checked)renderPreview();status.dataset.samples='0';
      progress.value=0;progress.hidden=true;
      if(!supported){status.textContent='GPU tracing unavailable · preview';return}
      if(!control.checked){status.textContent='Raster preview';return}
      if(measuring||markers){status.textContent='Measurement preview';return}
      if(document.hidden){status.textContent='Paused';return}
      progress.hidden=false;
      if(status.textContent!=='Refining image…')status.textContent='Refining image…';
      // Clock-only updates can retain the previous lit frame longer than a new camera pose.
      timer=setTimeout(()=>begin(version,keepImage?16:8),keepImage?0:180);
    }
  };
}
