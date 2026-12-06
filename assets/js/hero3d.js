// ProCripiq hero — Wintermute-like particle field (three.js, vendored r187).
// Scattered market "noise" on the left resolves into an ordered undulating
// ribbon toward the right. ~15% lime points, rest muted grey/cream. Pauses
// off-screen / on hidden tabs; single static frame under reduced-motion.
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
  var camera = new PerspectiveCamera(50, W / H, 0.1, 100);
  camera.position.set(-1.5, -8.5, 4.6);
  camera.lookAt(2.5, 2.0, -0.5);

  var cMuted = new Color(0x9aa09c);
  var cCream = new Color(0xe8dcc9);
  var cLime = new Color(0xc8ff2e);

  var positions = [], colors = [], seeds = [];

  function push(x, y, z, c) {
    positions.push(x, y, z);
    colors.push(c.r, c.g, c.b);
    seeds.push(Math.random());
  }

  // Ordered ribbon grid — dense on the right (structure), sparse & jittered left
  var COLS = 220, ROWS = 64;
  for (var i = 0; i < COLS; i++) {
    var u = i / (COLS - 1);                    // 0 = far left .. 1 = far right
    // skip probability: left side sparse, right side dense
    var keep = u > 0.42 ? 1.0 : (0.35 + u);
    for (var j = 0; j < ROWS; j++) {
      if (Math.random() > keep) continue;
      var v = j / (ROWS - 1);
      var noise = Math.max(0.12, 1.0 - u * 1.3);
      var x = (u - 0.42) * 30;                 // world x, right-biased
      var z = (v - 0.5) * 13;
      // to the right, points snap onto parallel bands → visible ribbons
      var banded = Math.round(z / 1.5) * 1.5;
      var zb = z * (1 - u) + banded * u;
      push(
        x + (Math.random() - 0.5) * 2.2 * noise,
        0,
        zb + (Math.random() - 0.5) * 2.2 * noise,
        Math.random() < 0.15 ? cLime : (Math.random() < 0.45 ? cCream : cMuted)
      );
    }
  }
  // extra free-floating noise cloud, left half only
  for (var s = 0; s < 900; s++) {
    push(
      -12 + Math.random() * 12,
      (Math.random() - 0.5) * 7,
      (Math.random() - 0.5) * 14,
      Math.random() < 0.10 ? cLime : cMuted
    );
  }

  var N = positions.length / 3;
  var geo = new BufferGeometry();
  geo.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geo.setAttribute('color', new Float32BufferAttribute(colors, 3));
  geo.setAttribute('aSeed', new Float32BufferAttribute(seeds, 1));

  var mat = new ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: AdditiveBlending,
    uniforms: { uTime: { value: 0 }, uDpr: { value: Math.min(window.devicePixelRatio || 1, 2) } },
    vertexShader: [
      'attribute float aSeed;',
      'varying vec3 vColor;',
      'varying float vAlpha;',
      'uniform float uTime; uniform float uDpr;',
      'void main() {',
      '  vColor = color;',
      '  vec3 p = position;',
      '  float u = clamp((p.x / 30.0) + 0.42, 0.0, 1.0);',
      // undulating surface: broad swell + ripple; calmer & tighter to the right
      '  float amp = mix(2.1, 0.65, u);',
      '  p.y += sin(p.x * 0.5 + uTime * 0.55 + p.z * 0.75) * amp;',
      '  p.y += sin(p.z * 1.25 + uTime * 0.85 + aSeed * 6.283) * amp * 0.35;',
      '  p.y += (aSeed - 0.5) * (1.0 - u) * 3.0;',       // scatter left
      '  vec4 mv = modelViewMatrix * vec4(p, 1.0);',
      '  gl_Position = projectionMatrix * mv;',
      '  gl_PointSize = (2.6 + aSeed * 3.4) * uDpr * (7.5 / -mv.z);',
      '  vAlpha = smoothstep(34.0, 9.0, -mv.z);',
      '  vAlpha *= mix(0.38, 1.0, smoothstep(0.0, 0.45, u));', // dim under left text
      '}'
    ].join('\n'),
    fragmentShader: [
      'varying vec3 vColor; varying float vAlpha;',
      'void main() {',
      '  vec2 d = gl_PointCoord - 0.5;',
      '  float a = smoothstep(0.5, 0.1, length(d));',
      '  gl_FragColor = vec4(vColor, a * 0.95 * vAlpha);',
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
    camera.position.x += (-1.5 + mx * 1.6 - camera.position.x) * 0.04;
    camera.position.z += (4.6 - my * 1.2 - camera.position.z) * 0.04;
    camera.lookAt(2.5, 2.0, -0.5);
    renderer.render(scene, camera);
    raf = requestAnimationFrame(frame);
  }
  function start() { if (raf === null && visible && !document.hidden) raf = requestAnimationFrame(frame); }
  function stop() { if (raf !== null) { cancelAnimationFrame(raf); raf = null; } }

  if (reduced) {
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
