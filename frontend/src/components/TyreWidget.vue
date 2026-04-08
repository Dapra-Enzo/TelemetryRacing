<template>
  <div class="tyre-card">
    <!-- Header : label + frein -->
    <div class="tyre-header">
      <span class="label">{{ tyre.label }}</span>
      <span class="brake-badge" :style="{ background: brakeColor, color: '#000' }">
        {{ tyre.brake_t }}°
      </span>
    </div>

    <!-- Heatmap F1-style : Outer | Middle | Inner -->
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

    <!-- Pression + usure -->
    <div class="stats-row">
      <span class="stat">{{ tyre.pressure.toFixed(1) }} psi</span>
      <span class="stat" :style="{ color: wearColor }">{{ (tyre.wear * 100).toFixed(0) }}%</span>
    </div>
    <div class="wear-bar">
      <div class="wear-fill" :style="{ width: (tyre.wear * 100) + '%', background: wearColor }"></div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({ tyre: Object })

function tempColor(t) {
  if (t < 60)  return '#1e3aff'   // froid
  if (t < 75)  return '#00b4cc'   // tiède
  if (t < 95)  return '#3daa10'   // optimal
  if (t < 110) return '#d4900f'   // chaud
  if (t < 125) return '#e07010'   // très chaud
  return '#e03030'                // critique
}

const brakeColor = computed(() => {
  const t = props.tyre.brake_t ?? 0
  if (t < 200) return '#3daa10'
  if (t < 400) return '#d4900f'
  if (t < 600) return '#e03030'
  return '#ff44ff'
})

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
  transition: background 0.3s;
}
.zone.mid { border-radius: 0; }
.zone-lbl { font-size: 8px; color: rgba(0,0,0,0.6); font-weight: 700; }
.zone-val { font-size: 10px; font-weight: 600; color: rgba(0,0,0,0.85); }
.stats-row {
  display: flex;
  justify-content: space-between;
}
.stat { font-size: 10px; color: #888; }
.wear-bar { height: 3px; background: #1e1e1e; border-radius: 2px; overflow: hidden; }
.wear-fill { height: 100%; border-radius: 2px; transition: width 0.2s; }
</style>
