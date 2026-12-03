import { useEffect, useRef } from 'react';

/* Living background: a WebGL shader of slow silk-like colour folds that glow toward the cursor / finger.
   Follows the site theme (html[data-theme]). Falls back to the CSS gradient in menu.css when WebGL is
   unavailable, and holds a still frame for people who prefer reduced motion. */
const VERT = 'attribute vec2 a_pos;varying vec2 v_uv;void main(){v_uv=a_pos*.5+.5;gl_Position=vec4(a_pos,0.,1.);}';

const FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
varying vec2 v_uv;
uniform float u_time;uniform vec2 u_res;uniform vec2 u_pointer;uniform float u_dark;
vec3 mod289(vec3 x){return x-floor(x*(1./289.))*289.;}
vec2 mod289(vec2 x){return x-floor(x*(1./289.))*289.;}
vec3 permute(vec3 x){return mod289(((x*34.)+1.)*x);}
float snoise(vec2 v){
  const vec4 C=vec4(.211324865405187,.366025403784439,-.577350269189626,.024390243902439);
  vec2 i=floor(v+dot(v,C.yy));vec2 x0=v-i+dot(i,C.xx);
  vec2 i1=(x0.x>x0.y)?vec2(1.,0.):vec2(0.,1.);
  vec4 x12=x0.xyxy+C.xxzz;x12.xy-=i1;i=mod289(i);
  vec3 p=permute(permute(i.y+vec3(0.,i1.y,1.))+i.x+vec3(0.,i1.x,1.));
  vec3 m=max(.5-vec3(dot(x0,x0),dot(x12.xy,x12.xy),dot(x12.zw,x12.zw)),0.);
  m=m*m;m=m*m;
  vec3 x=2.*fract(p*C.www)-1.;vec3 h=abs(x)-.5;vec3 ox=floor(x+.5);vec3 a0=x-ox;
  m*=1.79284291400159-.85373472095314*(a0*a0+h*h);
  vec3 g;g.x=a0.x*x0.x+h.x*x0.y;g.yz=a0.yz*x12.xz+h.yz*x12.yw;
  return 130.*dot(m,g);
}
float fbm(vec2 p){float v=0.;float a=.5;mat2 rot=mat2(.8,.6,-.6,.8);
  for(int i=0;i<4;i++){v+=a*snoise(p);p=rot*p*1.9+vec2(1.7,9.2);a*=.5;}return v;}
float hash12(vec2 p){vec3 p3=fract(vec3(p.xyx)*.1031);p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);}
void main(){
  vec2 uv=v_uv;float aspect=u_res.x/max(u_res.y,1.);
  vec2 p=(uv-.5)*vec2(aspect,1.);vec2 ptr=(u_pointer-.5)*vec2(aspect,1.);
  float t=u_time*.22;
  vec2 q=vec2(fbm(p*1.05+vec2(t,t*.7)),fbm(p*1.05+vec2(-t*.65,t*.85)));
  vec2 r=vec2(fbm(p*1.35+q*1.15+vec2(1.7,9.2)+t*.4),fbm(p*1.35+q*1.15+vec2(8.3,2.8)-t*.35));
  float flow=fbm(p*1.2+r*.95);
  float wave=.5+.5*sin(flow*5.2+p.x*1.6-p.y*1.1-t*1.6);
  float ribbon=smoothstep(.25,.92,wave)*.32;
  vec3 l_base=vec3(.980,.962,.938),l_peach=vec3(.945,.725,.525),l_lav=vec3(.815,.800,.945),l_rose=vec3(.940,.790,.885),l_gold=vec3(.995,.885,.735);
  vec3 d_base=vec3(.088,.062,.052),d_peach=vec3(.490,.205,.110),d_lav=vec3(.180,.165,.340),d_rose=vec3(.310,.155,.235),d_gold=vec3(.580,.310,.180);
  vec3 base=mix(l_base,d_base,u_dark),peach=mix(l_peach,d_peach,u_dark),lav=mix(l_lav,d_lav,u_dark),rose=mix(l_rose,d_rose,u_dark),gold=mix(l_gold,d_gold,u_dark);
  float wPeach=smoothstep(.68,-.50,uv.x+flow*.34-.12);
  float wLav=smoothstep(.28,1.02,uv.x+r.x*.28);
  float wRose=clamp(smoothstep(.62,-.10,uv.y+r.y*.26)*(1.-abs(uv.x-.5)*1.25),0.,1.);
  vec3 col=base;
  col=mix(col,peach,wPeach*(.78+.16*flow));
  col=mix(col,lav,wLav*(.74-.12*flow));
  col=mix(col,rose,wRose*.55);
  col=mix(col,gold,ribbon*(.55+.45*wPeach));
  float d=length(p-ptr);float glow=exp(-d*d*3.2);
  float ripple=sin(d*14.-u_time*2.4)*exp(-d*3.5)*.025;
  vec3 tint=mix(vec3(1.,.94,.84),vec3(.95,.58,.38),u_dark);
  col+=tint*(glow*mix(.22,.18,u_dark)+ripple);
  col+=(hash12(gl_FragCoord.xy+fract(u_time)*120.)-.5)*.024;
  float vig=smoothstep(1.2,.35,length(uv-.5)*1.35);
  col*=mix(.93,1.,vig);
  gl_FragColor=vec4(clamp(col,0.,1.),1.);
}`;

export default function ShaderBg() {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return undefined;
    const gl = canvas.getContext('webgl', { alpha: false, antialias: false, powerPreference: 'low-power' });
    if (!gl) return undefined; // CSS fallback stays visible

    const build = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
    };
    const vs = build(gl.VERTEX_SHADER, VERT);
    const fs = build(gl.FRAGMENT_SHADER, FRAG);
    if (!vs || !fs) return undefined;
    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return undefined;
    gl.useProgram(prog);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(prog, 'a_pos');
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);
    const U = (n) => gl.getUniformLocation(prog, n);
    const uTime = U('u_time'), uRes = U('u_res'), uPtr = U('u_pointer'), uDark = U('u_dark');

    const root = document.documentElement;
    const isDark = () => (root.dataset.theme !== 'light' ? 1 : 0);
    let dark = isDark(), darkTarget = dark;
    const mo = new MutationObserver(() => { darkTarget = isDark(); });
    mo.observe(root, { attributes: true, attributeFilter: ['data-theme'] });

    const ptr = { x: 0.38, y: 0.52 }, ptrT = { x: 0.38, y: 0.52 };
    const onMove = (e) => {
      ptrT.x = e.clientX / Math.max(window.innerWidth, 1);
      ptrT.y = 1 - e.clientY / Math.max(window.innerHeight, 1);
    };
    window.addEventListener('pointermove', onMove, { passive: true });

    /* The colours are soft, so a modest pixel ratio looks identical and keeps phones cool. */
    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 1.25);
      const w = Math.floor(window.innerWidth * dpr), h = Math.floor(window.innerHeight * dpr);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; gl.viewport(0, 0, w, h); }
    };
    window.addEventListener('resize', resize);
    resize();

    const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    const t0 = performance.now();
    let raf = 0, running = true;
    const frame = (now) => {
      if (!running) return;
      ptr.x += (ptrT.x - ptr.x) * 0.08;
      ptr.y += (ptrT.y - ptr.y) * 0.08;
      dark += (darkTarget - dark) * 0.08;
      gl.uniform1f(uTime, still ? 3.0 : (now - t0) * 0.001);
      gl.uniform2f(uRes, canvas.width, canvas.height);
      gl.uniform2f(uPtr, ptr.x, ptr.y);
      gl.uniform1f(uDark, dark);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
      raf = requestAnimationFrame(frame);
    };
    raf = requestAnimationFrame(frame);

    /* Stop drawing while the tab is hidden (saves battery on phones). */
    const onVis = () => {
      if (document.hidden) { running = false; cancelAnimationFrame(raf); }
      else if (!running) { running = true; raf = requestAnimationFrame(frame); }
    };
    document.addEventListener('visibilitychange', onVis);

    return () => {
      running = false;
      cancelAnimationFrame(raf);
      mo.disconnect();
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('resize', resize);
      document.removeEventListener('visibilitychange', onVis);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    };
  }, []);

  return <canvas ref={ref} className="menu-shader" aria-hidden="true" style={{ position: 'absolute', inset: 0, width: '100%', height: '100%', display: 'block' }} />;
}
