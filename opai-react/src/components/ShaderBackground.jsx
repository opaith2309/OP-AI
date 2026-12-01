import { useEffect, useRef } from 'react';

/* Full-window animated background for the landing page.
   One fixed canvas covers the whole viewport (not a box inside the hero), sits behind every section,
   and keeps running while you scroll. Pauses when the tab is hidden; draws a single still frame
   if the visitor prefers reduced motion. Falls back silently to the plain cream page if WebGL is missing. */

const VS = `attribute vec2 a_position;
void main(){ gl_Position = vec4(a_position, 0.0, 1.0); }`;

const FS = `precision highp float;
uniform float u_time;
uniform vec2 u_resolution;
uniform vec2 u_mouse;

vec3 mod289(vec3 x){ return x - floor(x * (1.0/289.0)) * 289.0; }
vec2 mod289(vec2 x){ return x - floor(x * (1.0/289.0)) * 289.0; }
vec3 permute(vec3 x){ return mod289(((x*34.0)+1.0)*x); }

float snoise(vec2 v){
  const vec4 C = vec4(0.211324865405187, 0.366025403784439, -0.577350269189626, 0.024390243902439);
  vec2 i  = floor(v + dot(v, C.yy));
  vec2 x0 = v - i + dot(i, C.xx);
  vec2 i1 = (x0.x > x0.y) ? vec2(1.0, 0.0) : vec2(0.0, 1.0);
  vec4 x12 = x0.xyxy + C.xxzz;
  x12.xy -= i1;
  i = mod289(i);
  vec3 p = permute(permute(i.y + vec3(0.0, i1.y, 1.0)) + i.x + vec3(0.0, i1.x, 1.0));
  vec3 m = max(0.5 - vec3(dot(x0,x0), dot(x12.xy,x12.xy), dot(x12.zw,x12.zw)), 0.0);
  m = m*m; m = m*m;
  vec3 x = 2.0 * fract(p * C.www) - 1.0;
  vec3 h = abs(x) - 0.5;
  vec3 ox = floor(x + 0.5);
  vec3 a0 = x - ox;
  m *= 1.79284291400159 - 0.85373472095314 * (a0*a0 + h*h);
  vec3 g;
  g.x  = a0.x * x0.x + h.x * x0.y;
  g.yz = a0.yz * x12.xz + h.yz * x12.yw;
  return 130.0 * dot(m, g);
}

void main(){
  vec2 uv = gl_FragCoord.xy / u_resolution.xy;
  vec2 mouse = u_mouse / u_resolution.xy;
  float t = u_time * 0.25;

  vec3 baseBg    = vec3(0.985, 0.980, 0.970);
  vec3 warmAmber = vec3(0.98, 0.85, 0.65);
  vec3 deepPeach = vec3(0.96, 0.70, 0.45);
  vec3 softSky   = vec3(0.90, 0.94, 0.98);
  vec3 sageTint  = vec3(0.92, 0.95, 0.91);

  vec2 p = uv * 2.0 - 1.0;
  p.x *= u_resolution.x / u_resolution.y;

  float n1 = snoise(vec2(p.x * 0.8 + t * 0.3, p.y * 0.8 - t * 0.2));
  float n2 = snoise(vec2(p.x * 1.2 - t * 0.25, p.y * 1.2 + t * 0.35 + n1 * 0.5));

  vec2 amberCenter = vec2(0.15 + sin(t * 0.5) * 0.08, 0.75 + cos(t * 0.4) * 0.08);
  float amberGlow = smoothstep(0.85, 0.1, length(uv - amberCenter) + n2 * 0.15);

  vec2 skyCenter = vec2(0.88 + cos(t * 0.45) * 0.06, 0.82 + sin(t * 0.35) * 0.06);
  float skyGlow = smoothstep(0.75, 0.1, length(uv - skyCenter) + n1 * 0.12);

  float mouseGlow = smoothstep(0.5, 0.05, length(uv - mouse)) * 0.25;

  vec3 color = baseBg;
  color = mix(color, warmAmber, amberGlow * 0.75);
  color = mix(color, deepPeach, pow(amberGlow, 2.5) * 0.6);
  color = mix(color, softSky, skyGlow * 0.45);
  color = mix(color, sageTint, clamp(n2 * 0.2, 0.0, 0.2));
  color += deepPeach * mouseGlow;

  float grain = (fract(sin(dot(gl_FragCoord.xy, vec2(12.9898, 78.233))) * 43758.5453) - 0.5) * 0.02;
  color += grain;
  gl_FragColor = vec4(color, 1.0);
}`;

export default function ShaderBackground() {
  const ref = useRef(null);

  useEffect(() => {
    const canvas = ref.current;
    if (!canvas) return undefined;
    const gl = canvas.getContext('webgl', { antialias: false, alpha: false, powerPreference: 'low-power' });
    if (!gl) return undefined;

    const compile = (type, src) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, src);
      gl.compileShader(s);
      return gl.getShaderParameter(s, gl.COMPILE_STATUS) ? s : null;
    };
    const vs = compile(gl.VERTEX_SHADER, VS);
    const fs = compile(gl.FRAGMENT_SHADER, FS);
    if (!vs || !fs) return undefined;
    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) return undefined;
    gl.useProgram(prog);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const pos = gl.getAttribLocation(prog, 'a_position');
    gl.enableVertexAttribArray(pos);
    gl.vertexAttribPointer(pos, 2, gl.FLOAT, false, 0, 0);
    const uTime = gl.getUniformLocation(prog, 'u_time');
    const uRes = gl.getUniformLocation(prog, 'u_resolution');
    const uMouse = gl.getUniformLocation(prog, 'u_mouse');

    /* Soft gradient: half resolution is invisible and keeps phones cool. */
    const SCALE = 0.5;
    const mouse = { x: 0.5, y: 0.5, tx: 0.5, ty: 0.5 };
    let w = 1, h = 1, raf = 0, running = false;

    const size = () => {
      w = Math.max(2, Math.round(window.innerWidth * SCALE));
      h = Math.max(2, Math.round(window.innerHeight * SCALE));
      canvas.width = w;
      canvas.height = h;
      gl.viewport(0, 0, w, h);
    };

    const draw = (ms) => {
      mouse.x += (mouse.tx - mouse.x) * 0.06;
      mouse.y += (mouse.ty - mouse.y) * 0.06;
      gl.uniform1f(uTime, ms * 0.001);
      gl.uniform2f(uRes, w, h);
      gl.uniform2f(uMouse, mouse.x * w, mouse.y * h);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    };
    const loop = (ms) => { draw(ms); raf = requestAnimationFrame(loop); };
    const start = () => { if (!running) { running = true; raf = requestAnimationFrame(loop); } };
    const stop = () => { running = false; cancelAnimationFrame(raf); };

    const onMove = (e) => {
      mouse.tx = e.clientX / window.innerWidth;
      mouse.ty = 1 - e.clientY / window.innerHeight;
    };
    const onResize = () => { size(); if (!running) draw(performance.now()); };
    const onVis = () => { if (document.hidden) stop(); else if (!reduce) start(); };

    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    size();
    if (reduce) draw(4000); else start();

    window.addEventListener('resize', onResize);
    window.addEventListener('mousemove', onMove, { passive: true });
    document.addEventListener('visibilitychange', onVis);
    return () => {
      stop();
      window.removeEventListener('resize', onResize);
      window.removeEventListener('mousemove', onMove);
      document.removeEventListener('visibilitychange', onVis);
      gl.getExtension('WEBGL_lose_context')?.loseContext();
    };
  }, []);

  return (
    <canvas
      ref={ref}
      aria-hidden="true"
      style={{ position: 'fixed', inset: 0, width: '100vw', height: '100vh', display: 'block', zIndex: -1, pointerEvents: 'none' }}
    />
  );
}
