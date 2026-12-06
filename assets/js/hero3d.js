// ProCripiq hero — Wintermute-like particle field (three.js, vendored r187).
// A few thousand points forming an undulating surface; market "noise" on the
// left resolves into a structured wave toward the right. Pauses off-screen /
// on hidden tabs; static frame under prefers-reduced-motion.
import {
  WebGLRenderer, Scene, PerspectiveCamera, BufferGeometry,
  Float32BufferAttribute, Points, ShaderMaterial, AdditiveBlending, Color
} from '../vendor/three.module.min.js';

(function () {
  var mount = document.querySelector('.hero-canvas');
  if (!mount) return;
  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  var renderer;
  try {
    renderer = new WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'low-power' });
  } catch (e) {
    mount.classList.add('hero-fallback');
    return;
  }

  var W = mount.clientWidth, H = mount.clientHeight;
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(W, H);
  mount.appendChild(renderer.domElement);

  var scene = new Scene();
  var camera = new PerspectiveCamera(55, W / H, 0.1, 100);
  camera.position.set(0, -7.5, 4.2);
  camera.lookAt(1.5, 2, -0.5);

  // grid of points — denser, structured plane on the right, scattered noise left
  var COLS = 160, ROWS = 46;
  var N = COLS * ROWS;
  var pos = new Float32Array(N * 3);
  var col = new Float32Array(N * 3);
  var seed = new Float32Array(N);
  var cMuted = new Color(0x8a8f8c);
  var cCream = new Color(0xe8dcc9);
  var cLime = new Color(0xc8ff2e);
  var k = 0;
  for (var i = 0; i < COLS; i++) {
    for (var j = 0; j < ROWS; j++) {
      var u = i / (COLS - 1);          // 0 left .. 1 right
      var v = j / (ROWS - 1);
      var x = (u - 0.35) * 26;
      var z = (v - 0.5) * 12;
      // noise amount fades to the right ("structure")
      var noise = Math.max(0.15, 1.0 - u * 1.15);
      pos[k * 3] = x + (Math.random() - 0.5) * 1.6 * noise;
      pos[k * 3 + 1] = 0;
      pos[k * 3 + 2] = z + (Math.random() - 0.5) * 1.6 * noise;
      seed[k] = Math.random();
      var r = Math.random();
      var c = r < 0.08 ? cLime : (r < 0.35 ? cCream : cMuted);
      col[k * 3] = c.r; col[k * 3 + 1] = c.g; col[k * 3 + 2] = c.b;
      k++;
    }
  }
  var geo = new BufferGeometry();
  geo.setAttribute('position', new Float32BufferAttribute(pos, 3));
  geo.setAttribute('color', new Float32BufferAttribute(col, 3));
  geo.setAttribute('aSeed', new Float32BufferAttribute(seed, 1));

  var mat = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uDpr: { value: Math.min(window.devicePixelRatio || 1, 2) } },
    vertexShader: [
      'attribute float aSeed;',
      'varying vec3 vColor;',
      'varying float vFade;',
      'uniform float uTime; uniform float uDpr;',
      'void main() {',
      '  vColor = color;',
      '  vec3 p = position;',
      '  float u = clamp((p.x / 26.0) + 0.35, 0.0, 1.0);',
      '  float amp = mix(1.6, 0.55, u);',           // calmer to the right
      '  p.y += sin(p.x * 0.55 + uTime * 0.6 + p.z * 0.8) * amp;',
      '  p.y += sin(p.z * 1.3 + uTime * 0.9 + aSeed * 6.28) * amp * 0.35;',
      '  p.y += (aSeed - 0.5) * (1.0 - u) * 2.4;', // scatter on the left
      '  vec4 mv = modelViewMatrix * vec4(p, 1.0);',
      '  gl_Position = projectionMatrix * mv;',
      '  gl_PointSize = (2.2 + aSeed * 2.4) * uDpr * (6.0 / -mv.z);',
      '  vFade = smoothstep(30.0, 8.0, -mv.z);',
      '}'
    ].join('\n'),
    fragmentShader: [
      'varying vec3 vColor; varying float vFade;',
      'void main() {',
      '  vec2 d = gl_PointCoord - 0.5;',
      '  float a = smoothstep(0.5, 0.12, length(d));',
      '  gl_FragColor = vec4(vColor, a * 0.85 * vFade);',
      '}'
    ].join('\n'),
    vertexColors: true
  });

  scene.add(new Points(geo, mat));

  var mx = 0, my = 0;
  window.addEventListener('mousemove', function (e) {
    mx = (e.clientX / window.innerWidth - 0.5);
    my = (e.clientY / window.innerHeight - 0.5);
  }, { passive: true });

  function resize() {
    W = mount.clientWidth; H = mount.clientHeight;
    camera.aspect = W / H; camera.updateProjectionMatrix();
    renderer.setSize(W, H);
  }
  window.addEventListener('resize', resize);

  var visible = true, raf = null, t = 0;
  function frame() {
    t += 0.016;
    mat.uniforms.uTime.value = t;
    camera.position.x += (mx * 1.4 - camera.position.x) * 0.04;
    camera.position.z += (4.2 - my * 1.2 - camera.position.z) * 0.04;
    camera.lookAt(1.5, 2, -0.5);
    renderer.render(scene, camera);
    raf = requestAnimationFrame(frame);
  }
  function start() { if (raf === null && visible && !document.hidden) raf = requestAnimationFrame(frame); }
  function stop() { if (raf !== null) { cancelAnimationFrame(raf); raf = null; } }

  if (reduced) {
    // single static frame
    mat.uniforms.uTime.value = 12.0;
    renderer.render(scene, camera);
    return;
  }
  if ('IntersectionObserver' in window) {
    new IntersectionObserver(function (en) {
      visible = en[0].isIntersecting;
      if (visible) start(); else stop();
    }, { threshold: 0.02 }).observe(mount);
  }
  document.addEventListener('visibilitychange', function () {
    if (document.hidden) stop(); else start();
  });
  start();
})();
