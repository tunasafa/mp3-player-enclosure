// Material parameters and photographic projection share the CAD millimetre datum.
function componentMaterial(tint,finish,photo,reserve){
  const finishes={
    pla:[.58,.02],pcb:[.47,.10],steel:[.30,.83],aluminium:[.39,.77],
    gold:[.32,.78],foil:[.34,.53],glass:[.10,.18],flex:[.48,.22],
    ceramic:[.5,.06],wire:[.59,.01],polymer:[.57,.02]
  };
  const [roughness,metalness]=finishes[finish];
  const color=Array.isArray(tint)?new THREE.Color(...tint):new THREE.Color(tint);
  const Material=finish==="glass"?THREE.MeshPhysicalMaterial:THREE.MeshStandardMaterial;
  const material=new Material({color,roughness,metalness,flatShading:finish!=="pla",
    transparent:reserve,opacity:reserve?.28:1,depthWrite:!reserve});
  if(finish==="glass"){material.clearcoat=1;material.clearcoatRoughness=.08}
  material.customProgramCacheKey=()=>finish+'-'+Boolean(photo);
  material.onBeforeCompile=shader=>{
    shader.vertexShader='varying vec3 partPosition;\n'+shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\npartPosition=position;');
    let declarations='varying vec3 partPosition;\n';
    let surface='';
    if(photo){
      Object.assign(shader.uniforms,{faceMap:{value:photo.texture},faceOrigin:{value:photo.origin},
        faceRight:{value:photo.right},faceDown:{value:photo.down}});
      declarations+='uniform sampler2D faceMap;uniform vec2 faceOrigin,faceRight,faceDown;\n';
      surface+=`
        vec2 delta=partPosition.xy-faceOrigin;
        vec2 uv=vec2(dot(delta,faceRight),1.0-dot(delta,faceDown));
        vec3 faceNormal=normalize(cross(dFdx(partPosition),dFdy(partPosition)));
        if(faceNormal.z>.92 && min(uv.x,uv.y)>=0.0 && max(uv.x,uv.y)<=1.0){
          diffuseColor.rgb=mix(diffuseColor.rgb,texture2D(faceMap,uv).rgb,PHOTO_STRENGTH);
        }
      `.replace('PHOTO_STRENGTH',finish==='steel'?'0.73':'0.95');
    }
    if(finish==='pla'){
      // At small scales fade the layer lines instead of aliasing them.
      surface+=`
        float band=partPosition.z*5.0;
        float contrast=1.0-smoothstep(.12,.65,fwidth(band));
        diffuseColor.rgb*=1.0+.06*cos(6.28318*band)*contrast;
      `;
    }
    shader.fragmentShader=declarations+shader.fragmentShader.replace('#include <color_fragment>',
      '#include <color_fragment>\n'+surface);
  };
  return material;
}

// One screen-space bounce against the rendered CAD depth. Empty space and rays
// leaving the viewport fall back to the studio environment already in the PBR pass.
function rayLighting(renderer,scene,camera){
  const target=new THREE.WebGLRenderTarget(1,1,{
    type:renderer.extensions.has('EXT_color_buffer_float')?THREE.HalfFloatType:THREE.UnsignedByteType,
    minFilter:THREE.LinearFilter,magFilter:THREE.LinearFilter,depthBuffer:true
  });
  target.samples=Math.min(4,renderer.capabilities.maxSamples);
  target.depthTexture=new THREE.DepthTexture(1,1,THREE.UnsignedIntType);
  const size=new THREE.Vector2();
  const uniforms={beauty:{value:target.texture},depthMap:{value:target.depthTexture},tracing:{value:true},
    invProjection:{value:camera.projectionMatrixInverse},projection:{value:camera.projectionMatrix},
    keyDirection:{value:new THREE.Vector3()},texel:{value:new THREE.Vector2()}};
  const pass=new THREE.ShaderMaterial({uniforms,depthTest:false,depthWrite:false,
    vertexShader:`varying vec2 uvScreen;void main(){uvScreen=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`
    uniform sampler2D beauty,depthMap;
    uniform bool tracing;
    uniform mat4 projection,invProjection;
    uniform vec3 keyDirection;
    uniform vec2 texel;
    varying vec2 uvScreen;
    vec3 eyePoint(vec2 uv){
      float z=texture2D(depthMap,uv).r;
      vec4 p=invProjection*vec4(uv*2.-1.,z*2.-1.,1.);
      return p.xyz/p.w;
    }
    bool trace(vec3 from,vec3 dir,float limit,out vec2 hit){
      for(int i=1;i<=16;i++){
        float t=float(i)/16.;
        vec3 p=from+dir*(.10+limit*t*t);
        vec4 clip=projection*vec4(p,1.);
        vec2 uv=clip.xy/clip.w*.5+.5;
        if(any(lessThanEqual(uv,vec2(0)))||any(greaterThanEqual(uv,vec2(1))))break;
        float gap=eyePoint(uv).z-p.z;
        if(gap>.06 && gap<.24+limit*t*.10){hit=uv;return true;}
      }
      return false;
    }
    void main(){
      vec4 base=texture2D(beauty,uvScreen);
      if(tracing && base.a>.98 && texture2D(depthMap,uvScreen).r<1.){
        vec3 p=eyePoint(uvScreen);
        vec3 left=p-eyePoint(uvScreen-vec2(texel.x,0.)),right=eyePoint(uvScreen+vec2(texel.x,0.))-p;
        vec3 down=p-eyePoint(uvScreen-vec2(0.,texel.y)),up=eyePoint(uvScreen+vec2(0.,texel.y))-p;
        vec3 n=normalize(cross(abs(left.z)<abs(right.z)?left:right,abs(down.z)<abs(up.z)?down:up));
        vec2 hit;
        if(dot(n,keyDirection)>.05 && trace(p+n*.11,keyDirection,7.,hit))base.rgb*=.78;
        vec3 reflection=reflect(vec3(0.,0.,-1.),n);
        if(trace(p+n*.16,reflection,13.,hit)){
          float fresnel=.025+.14*pow(1.-clamp(n.z,0.,1.),2.);
          base.rgb=mix(base.rgb,texture2D(beauty,hit).rgb,fresnel);
        }
      }
      gl_FragColor=base;
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`});
  const post=new THREE.Scene();
  post.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),pass));
  const postCamera=new THREE.Camera();
  return function draw(enabled){
    uniforms.tracing.value=enabled;
    renderer.getDrawingBufferSize(size);
    if(target.width!==size.x||target.height!==size.y)target.setSize(size.x,size.y);
    uniforms.texel.value.set(1/size.x,1/size.y);
    camera.updateMatrixWorld();
    uniforms.keyDirection.value.set(-.6,.85,1).transformDirection(camera.matrixWorldInverse);
    renderer.setRenderTarget(target);renderer.render(scene,camera);
    renderer.setRenderTarget(null);renderer.render(post,postCamera);
  };
}
