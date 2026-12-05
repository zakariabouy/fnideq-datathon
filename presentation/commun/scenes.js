// Socle des scènes d'aide à la lecture (D71) : la maquette de nuit en fond, voilée, et une planche 2D par-dessus.
// Données : donnees/scenes/scenes.json (src.viz.pitch.scenes) et donnees/recit/recit.json. Aucun chiffre n'est écrit dans les pages.
import { creerMaquette, fr, pfr, rangFr } from "./maquette.js";
export { fr, pfr, rangFr };
export const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"];
export const dateFr = iso => { const [a, m, j] = iso.split("-").map(Number); return `${j === 1 ? "1ᵉʳ" : j} ${MOIS[m - 1]} ${a}`; };
export const sansSigne = v => fr(Math.abs(v), 0, false);

export async function chargerScene(vue = [[1.2, 5.4, 11], [-2, 0.1, 0.6]]) {
  const [M, D] = await Promise.all([creerMaquette(), fetch("donnees/scenes/scenes.json").then(r => r.json())]);
  // Fond : la ville telle que le satellite la mesure (D59), sans rien d'autre.
  M.batiments(`void main() { gl_FragColor = nuit(vZone > 0.5 ? SEBTA : ORANGE, mesure()); }`);
  M.U.uAn.value = M.NA - 1;
  M.poserVue(vue);
  const elRecit = document.getElementById("recit"), elChiffre = document.getElementById("chiffre");
  let etape = -1, etapes = [];
  function allerA(n) {
    n = Math.max(0, Math.min(etapes.length - 1, n)); if (n === etape) return;
    const s = etapes[n]; etape = n;
    document.querySelectorAll("[data-etape]").forEach(el => el.classList.toggle("cache", +el.dataset.etape > n));
    elRecit.classList.add("cache"); setTimeout(() => { elRecit.textContent = s.recit; elRecit.classList.remove("cache"); }, M.fige ? 0 : 650);
    if (elChiffre) elChiffre.classList.toggle("cache", !s.chiffre);
    if (s.entree) s.entree(n);
    history.replaceState(null, "", "?etape=" + n + (M.fige ? "&fige=1" : ""));
  }
  function lancer(liste) {
    etapes = liste;
    M.touches({ avancer: () => allerA(etape + 1), reculer: () => allerA(etape - 1), rejouer: () => { etape = -1; allerA(0); } });
    allerA(+(M.params.get("etape") ?? 0));
    M.boucle(() => {});
  }
  return { M, D, C: D.chiffres, lancer };
}
