<template>
  <div class="tyre-card">
    <!-- En-tête : position du pneu (FL/FR/RL/RR) et température de frein -->
    <div class="tyre-header">
      <span class="label">{{ tyre.label }}</span>
      <!-- Badge température frein colorié selon la chaleur -->
      <span class="brake-badge" :style="{ background: brakeColor, color: '#000' }">
        {{ tyre.brake_t }}°
      </span>
    </div>

    <!-- Heatmap style F1 : 3 zones de température (Extérieur | Milieu | Intérieur) -->
    <!-- La zone médiane est plus large car elle est la plus représentative de l'usure -->
    <div class="heatmap">
      <div class="zone" :style="{ background: tempColor(tyre.temp_o) }">
        <span class="zone-lbl">O</span>
        <span class="zone-val">{{ tyre.temp_o }}°</span>
      </div>
      <div class="zone mid" :style="{ background: tempColor(tyre.temp_m) }">
        <span class="zone-lbl">M</span>
        <span class="zone-val">{{ tyre.temp_m }}°</span>
      </div>
      <div class="zone" :style="{ background: tempColor(tyre.temp_i) }">
        <span class="zone-lbl">I</span>
        <span class="zone-val">{{ tyre.temp_i }}°</span>
      </div>
    </div>

    <!-- Ligne pression + pourcentage d'usure colorié -->
    <div class="stats-row">
      <span class="stat">{{ tyre.pressure.toFixed(1) }} psi</span>
      <span class="stat" :style="{ color: wearColor }">{{ (tyre.wear * 100).toFixed(0) }}%</span>
    </div>
    <!-- Barre d'usure : se remplit de gauche à droite, change de couleur selon l'usure -->
    <div class="wear-bar">
      <div class="wear-fill" :style="{ width: (tyre.wear * 100) + '%', background: wearColor }"></div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

// ── Prop reçue depuis le Dashboard ───────────────────────────────────────────
// Le composant reçoit un objet pneu complet avec toutes ses métriques
const props = defineProps({ tyre: Object })

/**
 * Fonction qui retourne une couleur selon la température du pneu en °C.
 * Reproduit le code couleur standard utilisé en télémétrie F1 :
 * - Bleu    : pneu froid (< 60°C) — pas encore en température de travail
 * - Cyan    : pneu tiède (60-75°C) — montée en température
 * - Vert    : fenêtre optimale (75-95°C) — température idéale de fonctionnement
 * - Orange  : pneu chaud (95-110°C) — légèrement au-dessus de l'optimal
 * - Orange foncé : très chaud (110-125°C) — dégradation accélérée
 * - Rouge   : température critique (>125°C) — risque d'éclatement
 */
function tempColor(t) {
  if (t < 60)  return '#1e3aff'   // froid — pneu pas en température
  if (t < 75)  return '#00b4cc'   // tiède — montée en chauffe
  if (t < 95)  return '#3daa10'   // optimal — fenêtre de travail idéale
  if (t < 110) return '#d4900f'   // chaud — légèrement hors fenêtre
  if (t < 125) return '#e07010'   // très chaud — dégradation rapide
  return '#e03030'                // critique — risque élevé
}

/**
 * Couleur calculée du badge température de frein.
 * Les freins de course atteignent des températures bien plus élevées que les pneus.
 * - Vert  : < 200°C — freins froids (typique en sortie de pit)
 * - Ambre : 200-400°C — plage normale de fonctionnement
 * - Rouge : 400-600°C — freins très chauds, risque de fade
 * - Rose  : > 600°C — surchauffe critique
 */
const brakeColor = computed(() => {
  const t = props.tyre.brake_t ?? 0
  if (t < 200) return '#3daa10'
  if (t < 400) return '#d4900f'
  if (t < 600) return '#e03030'
  return '#ff44ff'
})

/**
 * Couleur calculée de la barre et du pourcentage d'usure.
 * L'usure est une valeur entre 0.0 (neuf) et 1.0 (complètement usé).
 * - Vert  : < 40% d'usure — pneu en bon état
 * - Ambre : 40-70% d'usure — attention, usure notable
 * - Rouge : > 70% d'usure — pneu très usé, pit stop recommandé
 */
const wearColor = computed(() => {
  const w = props.tyre.wear ?? 0
  if (w < 0.4) return '#3daa10'
  if (w < 0.7) return '#d4900f'
  return '#e03030'
})
</script>

<style scoped>
.tyre-card {
  background: #0f0f0f;
  border: 0.5px solid #2a2a2a;
  border-radius: 8px;
  padding: 7px 8px;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.tyre-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.label { font-size: 10px; color: #555; }
.brake-badge {
  font-size: 9px;
  font-weight: 600;
  padding: 1px 5px;
  border-radius: 3px;
  font-family: 'Courier New', monospace;
}
/* Heatmap 3 zones : O (extérieur) | M (milieu, plus large) | I (intérieur) */
.heatmap {
  display: grid;
  grid-template-columns: 1fr 1.4fr 1fr;
  gap: 2px;
  height: 52px;
  border-radius: 4px;
  overflow: hidden;
}
.zone {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  transition: background 0.3s;  /* Transition douce lors du changement de température */
}
.zone.mid { border-radius: 0; }
.zone-lbl { font-size: 8px; color: rgba(0,0,0,0.6); font-weight: 700; }
.zone-val { font-size: 10px; font-weight: 600; color: rgba(0,0,0,0.85); }
.stats-row {
  display: flex;
  justify-content: space-between;
}
.stat { font-size: 10px; color: #888; }
/* Barre d'usure : fond gris avec remplissage colorié qui croît de gauche à droite */
.wear-bar  { height: 3px; background: #1e1e1e; border-radius: 2px; overflow: hidden; }
.wear-fill { height: 100%; border-radius: 2px; transition: width 0.2s; }
</style>
