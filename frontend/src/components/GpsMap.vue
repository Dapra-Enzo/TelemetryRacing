<template>
  <div class="gps-wrap">
    <!-- En-tête : nom du circuit et nombre de points tracés -->
    <div class="gps-header">
      <span class="hl">tracé gps · {{ trackName }}</span>
      <span class="hl">{{ pointCount }} pts · tour {{ lap }}</span>
    </div>
    <!-- Canvas sur lequel le tracé GPS est dessiné via l'API Canvas 2D -->
    <canvas ref="canvas" :width="SIZE" :height="SIZE" class="gps-canvas"></canvas>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'

// ── Props reçues depuis le composant parent (Dashboard) ───────────────────────
const props = defineProps({
  posX:      { type: Number, default: 0 },       // Coordonnée X de la voiture dans le monde AC
  posZ:      { type: Number, default: 0 },       // Coordonnée Z de la voiture (profondeur)
  speed:     { type: Number, default: 0 },       // Vitesse actuelle en km/h (pour la coloration)
  lap:       { type: Number, default: 0 },       // Numéro de tour (pour réinitialiser le tracé)
  trackName: { type: String, default: '---' },   // Nom du circuit affiché dans l'en-tête
  status:    { type: String, default: 'OFF' },   // État du jeu — on ne trace qu'en mode LIVE
})

// Taille du canvas en pixels et marge intérieure pour le tracé
const SIZE   = 300
const MARGIN = 20

// Référence au canvas DOM et compteur de points affiché
const canvas     = ref(null)
const pointCount = ref(0)

// Points du tracé complet du circuit (accumulé sur toute la session)
const trackPoints = ref([])
// Points du tour en cours uniquement (réinitialisé à chaque nouveau tour)
const lapPoints   = ref([])

// Variables d'état internes (non réactives car mises à jour à chaque frame)
let lastLap   = -1         // Dernier numéro de tour traité
let minX      = Infinity   // Borne minimale X (pour normaliser les coordonnées)
let maxX      = -Infinity  // Borne maximale X
let minZ      = Infinity   // Borne minimale Z
let maxZ      = -Infinity  // Borne maximale Z
let animFrame = null       // Handle requestAnimationFrame (pour annulation propre)


/**
 * Fonction qui convertit une vitesse en km/h en une couleur RGB.
 * Gradient : bleu (0 km/h) → vert (70 km/h) → orange (140 km/h) → rouge (280+ km/h)
 * Permet de visualiser instantanément les zones de freinage et d'accélération.
 */
function speedToColor(spd) {
  const t = Math.min(1, spd / 280)
  if (t < 0.25) return `rgb(30,${Math.round(80 + t * 4 * 120)},${Math.round(255 - t * 4 * 55)})`
  if (t < 0.5)  { const u = (t - 0.25) * 4; return `rgb(${Math.round(30 + u * 170)},${Math.round(200 - u * 60)},0)` }
  if (t < 0.75) { const u = (t - 0.5)  * 4; return `rgb(${Math.round(200 + u * 55)},${Math.round(140 - u * 100)},0)` }
  return `rgb(255,${Math.round(40 - (t - 0.75) * 4 * 40)},0)`
}

/**
 * Fonction qui normalise une valeur entre 0 et 1 selon ses bornes min/max.
 * Utilisée pour projeter les coordonnées du monde AC dans l'espace du canvas.
 */
function norm(v, mn, mx) {
  return mx === mn ? 0.5 : (v - mn) / (mx - mn)
}

/**
 * Fonction qui convertit des coordonnées monde AC (x, z) en coordonnées canvas (px).
 * Applique la normalisation et les marges pour que le tracé reste centré.
 */
function toCanvas(x, z) {
  return [
    MARGIN + norm(x, minX, maxX) * (SIZE - MARGIN * 2),
    MARGIN + norm(z, minZ, maxZ) * (SIZE - MARGIN * 2),
  ]
}

/**
 * Fonction qui dessine le tracé GPS complet sur le canvas.
 *
 * Rendu en 4 passes :
 * 1. Fond sombre du circuit (trait épais gris foncé)
 * 2. Contour fin blanc semi-transparent (lisibilité)
 * 3. Tracé du tour en cours colorié par vitesse segment par segment
 * 4. Marqueur rouge de la position actuelle de la voiture
 * 5. Légende du gradient de couleur vitesse en bas du canvas
 */
function draw() {
  const ctx = canvas.value?.getContext('2d')
  if (!ctx) return

  // Réinitialisation du canvas
  ctx.clearRect(0, 0, SIZE, SIZE)
  ctx.fillStyle = '#0a0a0a'
  ctx.fillRect(0, 0, SIZE, SIZE)

  // Message d'attente si pas encore de données GPS
  if (trackPoints.value.length < 2) {
    ctx.fillStyle = '#333'
    ctx.font = '11px Courier New'
    ctx.textAlign = 'center'
    ctx.fillText('En attente GPS...', SIZE / 2, SIZE / 2)
    return
  }

  // ── Passe 1 : fond du circuit (trait large gris foncé) ────────────────────
  ctx.lineWidth = 7
  ctx.strokeStyle = '#1e1e1e'
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  ctx.beginPath()
  trackPoints.value.forEach((p, i) => {
    const [cx, cz] = toCanvas(p.x, p.z)
    i === 0 ? ctx.moveTo(cx, cz) : ctx.lineTo(cx, cz)
  })
  ctx.stroke()

  // ── Passe 2 : contour blanc semi-transparent (bord de piste) ─────────────
  ctx.lineWidth = 1.5
  ctx.strokeStyle = 'rgba(255,255,255,0.12)'
  ctx.beginPath()
  trackPoints.value.forEach((p, i) => {
    const [cx, cz] = toCanvas(p.x, p.z)
    i === 0 ? ctx.moveTo(cx, cz) : ctx.lineTo(cx, cz)
  })
  ctx.stroke()

  // ── Passe 3 : tracé du tour en cours colorié par vitesse ─────────────────
  // Chaque segment est dessiné individuellement avec la couleur correspondant
  // à la vitesse au moment où ce point a été enregistré
  if (lapPoints.value.length > 1) {
    for (let i = 1; i < lapPoints.value.length; i++) {
      const p0 = lapPoints.value[i - 1]
      const p1 = lapPoints.value[i]
      const [x0, z0] = toCanvas(p0.x, p0.z)
      const [x1, z1] = toCanvas(p1.x, p1.z)
      ctx.lineWidth = 3
      ctx.strokeStyle = speedToColor(p1.spd)
      ctx.beginPath()
      ctx.moveTo(x0, z0)
      ctx.lineTo(x1, z1)
      ctx.stroke()
    }
  }

  // ── Passe 4 : marqueur de position actuelle ────────────────────────────────
  // Cercle rouge avec halo et contour blanc pour bien le distinguer
  if (lapPoints.value.length > 0) {
    const last = lapPoints.value[lapPoints.value.length - 1]
    const [cx, cz] = toCanvas(last.x, last.z)
    // Halo rouge semi-transparent
    ctx.beginPath(); ctx.arc(cx, cz, 8, 0, Math.PI * 2)
    ctx.fillStyle = 'rgba(224,48,48,0.2)'; ctx.fill()
    // Point rouge central
    ctx.beginPath(); ctx.arc(cx, cz, 4, 0, Math.PI * 2)
    ctx.fillStyle = '#e03030'; ctx.fill()
    // Contour blanc
    ctx.beginPath(); ctx.arc(cx, cz, 4, 0, Math.PI * 2)
    ctx.strokeStyle = 'white'; ctx.lineWidth = 1; ctx.stroke()
  }

  // ── Passe 5 : légende du gradient de vitesse en bas du canvas ─────────────
  const gx = MARGIN, gy = SIZE - MARGIN - 6, gw = SIZE - MARGIN * 2
  const grad = ctx.createLinearGradient(gx, 0, gx + gw, 0)
  grad.addColorStop(0,    'rgb(30,80,255)')   // 0 km/h → bleu
  grad.addColorStop(0.33, 'rgb(30,200,0)')    // ~90 km/h → vert
  grad.addColorStop(0.66, 'rgb(255,140,0)')   // ~185 km/h → orange
  grad.addColorStop(1,    'rgb(255,0,0)')     // 280+ km/h → rouge
  ctx.fillStyle = grad; ctx.fillRect(gx, gy, gw, 4)
  // Labels de vitesse sous la barre
  ctx.fillStyle = '#444'; ctx.font = '9px Courier New'
  ctx.textAlign = 'left';   ctx.fillText('0',    gx,        gy + 14)
  ctx.textAlign = 'center'; ctx.fillText('140',  gx + gw/2, gy + 14)
  ctx.textAlign = 'right';  ctx.fillText('280+', gx + gw,   gy + 14)
}

// ── Mise à jour du tracé à chaque nouvelle donnée GPS ─────────────────────────
watch(() => [props.posX, props.posZ, props.speed, props.lap, props.status], () => {
  // On ne trace que pendant une session LIVE
  if (props.status !== 'LIVE') return

  const x = props.posX, z = props.posZ

  // Réinitialisation du tracé du tour au début d'un nouveau tour
  if (props.lap !== lastLap) {
    lastLap = props.lap
    lapPoints.value = []
  }

  // Mise à jour des bornes min/max pour la normalisation des coordonnées
  if (x < minX) minX = x; if (x > maxX) maxX = x
  if (z < minZ) minZ = z; if (z > maxZ) maxZ = z

  // Ajout d'un point au tracé du circuit si la voiture s'est suffisamment déplacée (>2m)
  // Limite le tableau à 5000 points pour éviter une consommation mémoire excessive
  const last = trackPoints.value[trackPoints.value.length - 1]
  const dist = last ? Math.sqrt((x - last.x) ** 2 + (z - last.z) ** 2) : 999
  if (dist > 2) {
    trackPoints.value.push({ x, z })
    if (trackPoints.value.length > 5000) trackPoints.value.shift()
  }

  // Ajout d'un point au tracé du tour en cours si la voiture s'est déplacée (>1m)
  // Seuil plus bas que le circuit pour avoir un tracé plus précis
  const lastL = lapPoints.value[lapPoints.value.length - 1]
  const distL = lastL ? Math.sqrt((x - lastL.x) ** 2 + (z - lastL.z) ** 2) : 999
  if (distL > 1) lapPoints.value.push({ x, z, spd: props.speed })

  pointCount.value = trackPoints.value.length

  // Annulation du frame précédent et planification du prochain rendu
  // (évite de dessiner plusieurs fois par tick)
  if (animFrame) cancelAnimationFrame(animFrame)
  animFrame = requestAnimationFrame(draw)
})

// Dessin initial au montage (canvas vide avec message d'attente)
onMounted(() => draw())

// Nettoyage lors de la destruction du composant
onUnmounted(() => {
  if (animFrame) cancelAnimationFrame(animFrame)
})
</script>

<style scoped>
.gps-wrap    { display: flex; flex-direction: column; gap: 6px; background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; padding: 10px; }
.gps-header  { display: flex; justify-content: space-between; }
.hl          { font-size: 10px; color: #555; font-family: 'Courier New', monospace; }
.gps-canvas  { border-radius: 6px; display: block; width: 100%; height: auto; }
</style>
