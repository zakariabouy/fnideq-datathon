// Socle commun des variantes de la scène « jumelle fantôme » (D69) : fantome_tours.html et fantome_rideau.html.
// Même maquette de nuit, mêmes données et mêmes règles que index.html (D58, D59, D61) et fantome.html (D68).
// Aucun chiffre n'est écrit ici : tout vient de donnees/recit/recit.json (src.viz.pitch.recit).
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

export const fr = (v, n = 0, signe = true) => (signe && v > 0 ? "+" : "") + v.toFixed(n).replace("-", "−").replace(".", ",");
export const pfr = p => p.toFixed(3).replace(".", ",");
export const rangFr = r => r + (r === 1 ? "ʳᵉ" : "ᵉ");
export const trimFr = q => q.replace("Q", " T");
export const interp = (tab, x) => { const a = Math.floor(x), b = Math.min(a + 1, tab.length - 1); return tab[a] * (1 - (x - a)) + tab[b] * (x - a); };
export const ease = x => x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;

export async function creerMaquette(COMMUNE = "Fnideq") {
  const [R, B, ZB] = await Promise.all([
    fetch("donnees/recit/recit.json").then(r => r.json()),
    fetch("donnees/recit/batiments.json").then(r => r.json()),
    fetch("donnees/recit/relief.bin").then(r => r.arrayBuffer()),
  ]);
  const Z = new Int16Array(ZB), RL = R.relief, ANNEES = R.annees, NA = ANNEES.length, NP = R.pixels.length;
  const EXAG = 1.3, KM = 1 / 1000;
  const X0 = RL.x_min, X1 = RL.x_min + RL.colonnes * RL.pas_m, Y1 = RL.y_max, Y0 = RL.y_max - RL.lignes * RL.pas_m;
  function altM(x, y) {                               // altitude mesurée (m), bilinéaire sur la grille de 40 m
    const fj = Math.min(Math.max((x - RL.x_min) / RL.pas_m - 0.5, 0), RL.colonnes - 1.001);
    const fi = Math.min(Math.max((RL.y_max - y) / RL.pas_m - 0.5, 0), RL.lignes - 1.001);
    const i = Math.floor(fi), j = Math.floor(fj), di = fi - i, dj = fj - j, c = RL.colonnes;
    return (Z[i * c + j] * (1 - di) * (1 - dj) + Z[i * c + j + 1] * (1 - di) * dj
          + Z[(i + 1) * c + j] * di * (1 - dj) + Z[(i + 1) * c + j + 1] * di * dj) / 10;
  }
  const sY = m => m * EXAG * KM;
  const v3 = (x, y, z = altM(x, y)) => new THREE.Vector3(x * KM, sY(z), -y * KM);

  // --- contrôle synthétique (reports/tables/sc_trajectoires_elargi.csv, D15) et convention de la jumelle (D68)
  const TR = R.trajectoires, Q = TR.trimestres, NQ = Q.length, S = TR.communes[COMMUNE];
  const I2 = Q.indexOf(TR.debut_phases[2]);            // premier trimestre après le choc (2019T4)
  const SYN_AN = ANNEES.map(a => { const v = S.synthetique.filter((_, i) => Q[i].startsWith(a)); return v.reduce((s, x) => s + x, 0) / v.length; });
  const AN_BASE = ANNEES.map((a, i) => [a, i]).filter(([a]) => a >= 2014 && a <= 2018).map(([, i]) => i);   // base 100 de l'indice
  const anDe = tq => Math.min(NA - 1, Math.max(0, (tq - 1.5) / 4));      // trimestre → axe des années (valeur posée au milieu de l'année)
  const radTab = new Float32Array(NP * NA);
  R.pixels.forEach((p, k) => p.rad.forEach((v, a) => { radTab[a * NP + k] = v == null ? 0 : v; }));
  const basePix = k => AN_BASE.reduce((s, a) => s + radTab[a * NP + k], 0) / AN_BASE.length;   // lumière moyenne 2014-2018 du pixel
  const radAn = (k, an) => { const a0 = Math.floor(an), f = an - a0, a1 = Math.min(a0 + 1, NA - 1); return radTab[a0 * NP + k] * (1 - f) + radTab[a1 * NP + k] * f; };
  const ANNEAU = R.communes[COMMUNE].anneau;
  const dansAnneau = (x, y) => { let d = false;
    for (let i = 0, j = ANNEAU.length - 1; i < ANNEAU.length; j = i++) { const [xi, yi] = ANNEAU[i], [xj, yj] = ANNEAU[j];
      if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) d = !d; }
    return d; };

  // --- rendu : réglages de nuit de index.html
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance", preserveDrawingBuffer: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(innerWidth, innerHeight);
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.15;
  document.body.prepend(renderer.domElement);
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x05070d); scene.fog = new THREE.FogExp2(0x05070d, 0.012);
  const camera = new THREE.PerspectiveCamera(36, innerWidth / innerHeight, 0.02, 400);
  scene.add(new THREE.HemisphereLight(0xdde8ff, 0x3a3026, 0.08));
  const lune = new THREE.DirectionalLight(0x8fa6d8, 0.55); lune.position.set(-20, 30, -10); scene.add(lune);
  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(innerWidth, innerHeight), 0.42, 0.35, 0.8));
  composer.addPass(new OutputPass());

  // --- maquette : relief drapé de Sentinel-2, mer, socle (D58)
  const texSol = await new THREE.TextureLoader().loadAsync("donnees/prefecture/sol.png");
  texSol.colorSpace = THREE.SRGBColorSpace; texSol.anisotropy = renderer.capabilities.getMaxAnisotropy();
  {
    const nc = RL.colonnes, nl = RL.lignes, pos = new Float32Array(nc * nl * 3), uv = new Float32Array(nc * nl * 2), SL = R.sol;
    for (let i = 0; i < nl; i++) for (let j = 0; j < nc; j++) {
      const k = i * nc + j, x = RL.x_min + (j + 0.5) * RL.pas_m, y = RL.y_max - (i + 0.5) * RL.pas_m, z = Z[k] / 10;
      pos[3 * k] = x * KM; pos[3 * k + 1] = z <= 0.6 ? -0.03 : sY(z); pos[3 * k + 2] = -y * KM;
      uv[2 * k] = (x - SL.x_min) / (SL.largeur * SL.pas_m); uv[2 * k + 1] = 1 - (SL.y_max - y) / (SL.hauteur * SL.pas_m);
    }
    const idx = new Uint32Array((nc - 1) * (nl - 1) * 6); let n = 0;
    for (let i = 0; i < nl - 1; i++) for (let j = 0; j < nc - 1; j++) { const a = i * nc + j, b = a + 1, c = a + nc, d = c + 1; idx.set([a, c, b, b, c, d], n); n += 6; }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3)); g.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
    g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals();
    scene.add(new THREE.Mesh(g, new THREE.MeshStandardMaterial({ map: texSol, color: 0x3b4763, roughness: 0.95, metalness: 0 })));
    const ax = (X0 + RL.pas_m / 2) * KM, bx = (X1 - RL.pas_m / 2) * KM, az = -(Y1 - RL.pas_m / 2) * KM, bz = -(Y0 + RL.pas_m / 2) * KM;
    const gm = new THREE.PlaneGeometry(bx - ax, bz - az); gm.rotateX(-Math.PI / 2); gm.translate((ax + bx) / 2, 0.0006, (az + bz) / 2);
    scene.add(new THREE.Mesh(gm, new THREE.MeshStandardMaterial({ color: new THREE.Color(0.015, 0.02, 0.04), roughness: 0.32, metalness: 0.15 })));
  }
  // --- frontière de Ceuta, pour le repère
  for (const ligne of R.frontiere) {
    const pts = [];
    for (let k = 0; k < ligne.length - 1; k++) {
      const [xa, ya] = ligne[k], [xb, yb] = ligne[k + 1], n = Math.max(1, Math.ceil(Math.hypot(xb - xa, yb - ya) / 20));
      for (let s = 0; s < n; s++) { const x = xa + (xb - xa) * s / n, y = ya + (yb - ya) * s / n; pts.push(v3(x, y, altM(x, y) + 12)); }
    }
    scene.add(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), pts.length * 2, 0.008, 6, false),
                             new THREE.MeshBasicMaterial({ color: new THREE.Color(0.5, 0.56, 0.72), toneMapped: false })));
  }

  // --- bâtiments : empreintes Overture, hauteur mesurée (D59). Attributs : pixel VIIRS, zone, lumière de base, appartenance à la commune.
  const texRad = new THREE.DataTexture(radTab, NP, NA, THREE.RedFormat, THREE.FloatType);
  texRad.minFilter = texRad.magFilter = THREE.NearestFilter; texRad.needsUpdate = true;
  const U = { uRad: { value: texRad }, uNP: { value: NP }, uNA: { value: NA }, uAn: { value: 0 }, uK: { value: 0.0085 }, uSyn: { value: 1 },
              uFog: { value: new THREE.Color(0x05070d) }, uFogD: { value: 0.012 } };
  const VERT = `
    attribute float aPix; attribute float aZone; attribute float aBase; attribute float aCom;
    varying vec3 vW; varying float vPix; varying float vZone; varying float vBase; varying float vCom; varying float vProf;
    void main() { vec4 w = modelMatrix * vec4(position, 1.0); vW = w.xyz; vPix = aPix; vZone = aZone; vBase = aBase; vCom = aCom;
      vec4 mv = viewMatrix * w; vProf = -mv.z; gl_Position = projectionMatrix * mv; }`;
  // début commun des shaders de fragment : normale, toit, radiance mesurée de l'année (ligne droite d'une année à la suivante, D59)
  const FRAG = `
    uniform sampler2D uRad; uniform float uNP, uNA, uAn, uK, uSyn, uFogD; uniform vec3 uFog;
    varying vec3 vW; varying float vPix; varying float vZone; varying float vBase; varying float vCom; varying float vProf;
    float rad(float a) { return texture2D(uRad, vec2((vPix + 0.5) / uNP, (a + 0.5) / uNA)).r; }
    float mesure() { if (vPix < 0.0) return 0.0; float a0 = floor(uAn); return mix(rad(a0), rad(min(a0 + 1.0, uNA - 1.0)), uAn - a0); }
    const vec3 ORANGE = vec3(1.0, 0.6, 0.26), SEBTA = vec3(0.55, 0.76, 1.0), JUMELLE = vec3(0.57, 0.68, 0.79);   // JUMELLE : même luminance que ORANGE
    vec4 nuit(vec3 teinte, float l) {
      vec3 n = normalize(cross(dFdx(vW), dFdy(vW))); float toit = step(0.6, abs(n.y));
      vec3 c = vec3(0.018, 0.02, 0.028) + teinte * l * uK * (0.75 + 0.25 * toit);
      return vec4(mix(c, uFog, 1.0 - exp(-uFogD * uFogD * vProf * vProf)), 1.0);
    }`;
  let nCommune = 0;
  function batiments(fragment, uniformes = {}) {
    const pos = [], aPix = [], aZone = [], aBase = [], aCom = [];
    nCommune = 0;
    for (const [zone, hdm, k, a] of B.b) {
      const n = a.length / 2, pts = []; let cx = 0, cy = 0;
      for (let i = 0; i < n; i++) { const x = a[2 * i] / 10, y = a[2 * i + 1] / 10; pts.push([x, y]); cx += x; cy += y; }
      cx /= n; cy /= n;
      const z0 = sY(altM(cx, cy) - 1), z1 = z0 + sY(hdm / 10 + 1);
      const com = (k >= 0 ? R.pixels[k].z === COMMUNE : (zone === 0 && dansAnneau(cx, cy))) ? 1 : 0, base = k >= 0 ? basePix(k) : 0; nCommune += com;
      const pousser = (x, y, z) => { pos.push(x * KM, z, -y * KM); aPix.push(k); aZone.push(zone); aBase.push(base); aCom.push(com); };
      for (let i = 0; i < n; i++) { const [xa, ya] = pts[i], [xb, yb] = pts[(i + 1) % n];
        pousser(xa, ya, z0); pousser(xb, yb, z0); pousser(xb, yb, z1); pousser(xa, ya, z0); pousser(xb, yb, z1); pousser(xa, ya, z1); }
      for (const t of THREE.ShapeUtils.triangulateShape(pts.map(([x, y]) => new THREE.Vector2(x, y)), [])) for (const v of t) pousser(pts[v][0], pts[v][1], z1);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    for (const [nom, t] of [["aPix", aPix], ["aZone", aZone], ["aBase", aBase], ["aCom", aCom]]) g.setAttribute(nom, new THREE.Float32BufferAttribute(t, 1));
    Object.assign(U, uniformes);
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: U, side: THREE.DoubleSide, vertexShader: VERT, fragmentShader: FRAG + fragment }));
    scene.add(m); return m;
  }

  // --- étiquettes 3D (texte HTML projeté)
  const etiquettes = [], vp = new THREE.Vector3();
  function etiquette(html, pos, visible = () => 1, classe = "") {
    const el = document.createElement("div"); el.className = "etiquette " + classe; el.innerHTML = html;
    document.getElementById("etiquettes").appendChild(el);
    const e = { el, pos, visible }; etiquettes.push(e); return e;
  }
  function poserEtiquettes() {
    for (const e of etiquettes) {
      const o = e.visible(); if (o < 0.01) { e.el.style.opacity = 0; continue; }
      vp.copy(e.pos()).project(camera);
      e.el.style.opacity = vp.z < 1 && Math.abs(vp.x) < 1.1 && Math.abs(vp.y) < 1.1 ? o : 0;
      e.el.style.left = ((vp.x + 1) / 2 * innerWidth) + "px"; e.el.style.top = ((1 - vp.y) / 2 * innerHeight) + "px";
    }
  }
  { const ps = R.pixels.filter(p => p.z === "Ceuta"), x = ps.reduce((s, p) => s + p.x, 0) / ps.length, y = ps.reduce((s, p) => s + p.y, 0) / ps.length;
    etiquette(`<div class="nom">Sebta</div>`, () => v3(x, y, altM(x, y) + 150), () => 0.8, "petite bleue"); }

  // --- caméra, exploration libre, boucle
  const params = new URLSearchParams(location.search), fige = params.get("fige") === "1";
  const cible = new THREE.Vector3(), vA = new THREE.Vector3(), vB = new THREE.Vector3();
  const controles = new OrbitControls(camera, renderer.domElement);
  controles.enabled = false; controles.enableDamping = true; controles.maxPolarAngle = Math.PI * 0.49; controles.minDistance = 0.8; controles.maxDistance = 60;
  let cam = null, libre = false;
  const elLibre = document.getElementById("libre");
  function poserLibre(on) { libre = on; controles.enabled = on; if (elLibre) elLibre.style.opacity = on ? 1 : 0; if (on) { cam = null; controles.target.copy(cible); } }
  function poserVue([p, c]) { camera.position.set(...p); cible.set(...c); camera.lookAt(cible); }
  function allerVue([p, c], d = 5200) { poserLibre(false); cam = { t0: performance.now(), d: fige ? 1 : d, p0: camera.position.clone(), c0: cible.clone(), p1: new THREE.Vector3(...p), c1: new THREE.Vector3(...c) }; }
  addEventListener("resize", () => { camera.aspect = innerWidth / innerHeight; camera.updateProjectionMatrix(); renderer.setSize(innerWidth, innerHeight); composer.setSize(innerWidth, innerHeight); });
  function touches({ avancer, reculer, rejouer }) {
    addEventListener("keydown", e => {
      if (["ArrowRight", " ", "PageDown", "Enter"].includes(e.key)) { e.preventDefault(); avancer(); }
      if (["ArrowLeft", "PageUp", "Backspace"].includes(e.key)) { e.preventDefault(); reculer(); }
      if (e.key === "r" || e.key === "R") rejouer();
      if (e.key === "l" || e.key === "L") poserLibre(!libre);
      if (e.key === "f" || e.key === "F") (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen());
    });
  }
  const horloge = new THREE.Clock();
  function boucle(image) {
    const chargement = document.getElementById("chargement"); chargement.style.opacity = 0; setTimeout(() => chargement.remove(), 1300);
    renderer.setAnimationLoop(() => {
      const now = performance.now(), t = horloge.getElapsedTime();
      if (cam) {
        const k = ease(Math.min(1, (now - cam.t0) / cam.d));
        vA.lerpVectors(cam.p0, cam.p1, k); vB.lerpVectors(cam.c0, cam.c1, k);
        if (!fige) { vA.x += Math.sin(t * 0.11) * 0.2 * k; vA.y += Math.sin(t * 0.15) * 0.1 * k; }      // respiration lente
        camera.position.copy(vA); cible.copy(vB); camera.lookAt(cible);
      } else if (libre) { controles.update(); cible.copy(controles.target); }
      image(now, t); poserEtiquettes(); composer.render();
    });
  }

  return { THREE, R, C: R.chiffres, COMMUNE, ANNEES, NA, NP, Q, NQ, S, I2, TR, SYN_AN, KM, altM, sY, v3, radAn, basePix, anDe, U,
           renderer, scene, camera, batiments, nCommune: () => nCommune, etiquette, params, fige, estLibre: () => libre, poserVue, allerVue, touches, boucle };
}
