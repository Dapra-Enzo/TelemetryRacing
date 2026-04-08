<template>
  <!-- Jauge RPM dessinée en SVG — arc de cercle rouge proportionnel au régime -->
  <div style="display:flex;justify-content:center">
    <svg viewBox="0 0 160 130" width="155">
      <!-- Arc de fond (gris foncé) : représente la plage RPM complète -->
      <path :d="arcPath(0, 1)" fill="none" stroke="#1e1e1e" stroke-width="10" stroke-linecap="round"/>
      <!-- Zone rouge limite (dernier 15% de la plage) : zone de danger moteur -->
      <path :d="arcPath(0.85, 1)" fill="none" stroke="rgba(224,48,48,0.2)" stroke-width="10"/>
      <!-- Arc actif (rouge) : longueur proportionnelle au régime actuel -->
      <path :d="arcPath(0, rpmPct)" fill="none" stroke="#e03030" stroke-width="10" stroke-linecap="round"/>
      <!-- Cercle décoratif intérieur -->
      <circle cx="80" cy="86" r="52" fill="none" stroke="#1a1a1a" stroke-width="0.5"/>
      <!-- Valeur RPM numérique au centre -->
      <text x="80" y="82" text-anchor="middle" font-size="18" font-weight="500" fill="#e8e8e8" font-family="Courier New">{{ rpm.toLocaleString() }}</text>
      <!-- Label "rpm" sous la valeur -->
      <text x="80" y="96" text-anchor="middle" font-size="10" fill="#555" font-family="Courier New">rpm</text>
      <!-- Badge rapport de boîte : fond rouge translucide avec bordure -->
      <rect x="63" y="104" width="34" height="18" rx="4" fill="rgba(224,48,48,0.1)" stroke="#2a2a2a" stroke-width="0.5"/>
      <!-- Rapport de boîte affiché (R / N / 1 à 7) -->
      <text x="80" y="117" text-anchor="middle" font-size="11" font-weight="500" fill="#e03030" font-family="Courier New">{{ gear }}</text>
      <!-- Labels min/max de la plage RPM aux extrémités de l'arc -->
      <text x="18"  y="126" font-size="8" fill="#444" font-family="Courier New">0</text>
      <text x="142" y="126" text-anchor="end" font-size="8" fill="#444" font-family="Courier New">{{ Math.round(maxRpm / 1000) }}k</text>
    </svg>
  </div>
</template>

<script setup>
import { computed } from 'vue'

// ── Props reçues depuis le Dashboard ─────────────────────────────────────────
const props = defineProps({
  rpm:    { type: Number, default: 0 },      // Régime moteur actuel en tr/min
  maxRpm: { type: Number, default: 9000 },   // Régime maximum de la voiture (lu depuis AC static)
  gear:   { type: String, default: 'N' },    // Rapport affiché (R/N/1-7)
})

/**
 * Pourcentage RPM normalisé entre 0 et 1.
 * Utilisé pour calculer la longueur de l'arc SVG actif.
 * Plafonné à 1.0 même si le régime dépasse le maximum.
 */
const rpmPct = computed(() => Math.min(1, props.rpm / props.maxRpm))

/**
 * Fonction qui convertit des coordonnées polaires en coordonnées cartésiennes (x, y).
 * Utilisée pour calculer les points de départ et d'arrivée des arcs SVG.
 * L'angle est décalé de -90° car SVG démarre les angles à 3h (droite) et non en haut.
 */
function polarToXY(cx, cy, r, a) {
  const rad = (a - 90) * Math.PI / 180
  return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)]
}

/**
 * Fonction qui génère le chemin SVG d'un arc de cercle.
 *
 * L'arc démarre à 210° (bas-gauche) et couvre 300° au total,
 * ce qui laisse une ouverture de 60° en bas au centre.
 * Les paramètres s et e sont des fractions (0.0 à 1.0) de la plage totale.
 *
 * Paramètre s : fraction de départ (0 = début de l'arc)
 * Paramètre e : fraction de fin   (1 = fin de l'arc = maxRpm)
 */
function arcPath(s, e) {
  const cx = 80, cy = 86, r = 62
  const [x1, y1] = polarToXY(cx, cy, r, 210 + s * 300)
  const [x2, y2] = polarToXY(cx, cy, r, 210 + e * 300)
  // Le flag large-arc (4e paramètre) vaut 1 si l'arc couvre plus de 180°
  return `M ${x1} ${y1} A ${r} ${r} 0 ${(e - s) * 300 > 180 ? 1 : 0} 1 ${x2} ${y2}`
}
</script>
