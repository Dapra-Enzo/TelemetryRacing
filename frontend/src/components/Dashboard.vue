<template>
  <div class="dash">

    <!-- Header info -->
    <div class="header">
      <div class="hi"><span class="hl">driver</span><span class="hv">{{ d.player||'---' }}</span></div>
      <div class="hi"><span class="hl">car</span><span class="hv">{{ d.car||'---' }}</span></div>
      <div class="hi"><span class="hl">circuit</span><span class="hv">{{ d.track||'---' }}</span></div>
      <div class="hi"><span class="hl">mode</span><span class="hv">{{ d.is_online?'ONLINE':'OFFLINE' }}</span></div>
      <div class="hi live"><span class="hl">tour actuel</span><span class="hv big">{{ msToStr(d.lap_ms) }}</span></div>
      <div class="hi"><span class="hl">delta</span><span class="hv" :class="delta>=0?'red':'green'">{{ delta>=0?'+':'' }}{{ (delta/1000).toFixed(3) }}s</span></div>
      <div class="hi"><span class="hl">best</span><span class="hv purple">{{ msToStr(d.best_lap_ms) }}</span></div>
      <div class="hi"><span class="hl">lap</span><span class="hv">{{ d.lap??'--' }}</span></div>
      <div class="hi" :class="wsOk?'ok':'err'"><span class="hl">ws</span><span class="hv">{{ wsOk?'LIVE':'OFF' }}</span></div>
    </div>

    <!-- Bande micro-secteurs -->
    <div class="micro-strip" title="Micro-secteurs (30 segments) — violet=best, vert=bon, jaune=plus lent">
      <div
        v-for="i in 30" :key="i"
        class="micro-cell"
        :style="{ background: microColor(i-1) }"
        :title="`Seg ${i}`"
      ></div>
      <!-- Marqueurs de secteur S1/S2/S3 -->
      <div class="sector-mark" style="left: 33.3%">S2</div>
      <div class="sector-mark" style="left: 66.6%">S3</div>
    </div>

    <div class="main">
      <!-- Gauche : RPM + GPS -->
      <div class="left-col">
        <div class="panel">
          <RpmGauge :rpm="d.rpms??0" :max-rpm="d.max_rpm??9000" :gear="d.gear??'N'"/>
          <div class="bars">
            <div class="bar-row"><span class="hl">fuel</span><div class="track"><div class="fill amber" :style="{width:fuelPct+'%'}"></div></div><span class="bv">{{ d.fuel??0 }}L</span></div>
            <div class="bar-row"><span class="hl">turbo</span><div class="track"><div class="fill purple" :style="{width:turboPct+'%'}"></div></div><span class="bv">{{ d.turbo??0 }}</span></div>
          </div>
        </div>
        <GpsMap :pos-x="d.pos_x??0" :pos-z="d.pos_z??0" :speed="d.speed??0" :lap="d.lap??0" :track-name="d.track??'---'" :status="d.status??'OFF'"/>
      </div>

      <!-- Centre : vitesse + inputs + secteurs -->
      <div class="panel center">
        <div class="speed-row">
          <div>
            <div class="hl">vitesse</div>
            <div class="speed">{{ Math.round(d.speed??0) }}</div>
            <div class="sline"></div>
            <div class="hl">km/h</div>
          </div>
          <div class="gear" :class="d.brake>0.05?'brk':d.throttle>0.05?'thr':''">{{ d.gear??'N' }}</div>
          <div class="mini">
            <div><span class="hl">G-lat</span><span class="sv amber">{{ d.g_lat?.toFixed(2)??'0.00' }}g</span></div>
            <div><span class="hl">G-lon</span><span class="sv red">{{ d.g_lon?.toFixed(2)??'0.00' }}g</span></div>
            <div><span class="hl">air</span><span class="sv">{{ d.air_temp??'--' }}°</span></div>
            <div><span class="hl">piste</span><span class="sv">{{ d.road_temp??'--' }}°</span></div>
            <div><span class="hl">grip</span><span class="sv">{{ d.grip??'--' }}</span></div>
            <div><span class="hl">DRS</span><span class="sv" :class="d.drs?'green':'muted'">{{ d.drs?'ON':'OFF' }}</span></div>
          </div>
        </div>

        <div class="inputs">
          <div class="ir"><span class="hl w50">throttle</span><div class="track"><div class="fill green" :style="{width:((d.throttle??0)*100)+'%'}"></div></div><span class="bv">{{ Math.round((d.throttle??0)*100) }}%</span></div>
          <div class="ir"><span class="hl w50">brake</span><div class="track"><div class="fill red" :style="{width:((d.brake??0)*100)+'%'}"></div></div><span class="bv">{{ Math.round((d.brake??0)*100) }}%</span></div>
          <div class="ir"><span class="hl w50">steering</span><div class="track st"><div class="sc"></div><div class="fill amber sf" :style="steerStyle"></div></div><span class="bv">{{ d.steer?.toFixed(1)??'0.0' }}°</span></div>
        </div>

        <!-- Secteurs améliorés -->
        <div class="sectors">
          <div
            v-for="(s, i) in sectorDisplay"
            :key="i"
            class="sec"
            :class="{ active: i === (d.sector??0), done: i < (d.sector??0) }"
            :style="{ borderLeftColor: sectorColor(i) }"
          >
            <div class="sec-top">
              <span class="hl">S{{ i+1 }}</span>
              <span class="sec-delta" v-if="s.delta !== null" :class="s.delta <= 0 ? 'green' : 'red'">
                {{ s.delta > 0 ? '+' : '' }}{{ (s.delta/1000).toFixed(3) }}
              </span>
            </div>
            <div class="sv" :style="{ color: sectorColor(i) }">{{ msToStr(s.time) }}</div>
            <div class="sec-best" v-if="bestSectors[i]">best {{ msToStr(bestSectors[i]) }}</div>
          </div>
          <div class="sec total">
            <div class="hl">total</div>
            <div class="sv purple">{{ msToStr(d.lap_ms) }}</div>
          </div>
        </div>
      </div>

      <!-- Droite : pneus -->
      <div class="panel">
        <div class="hl" style="margin-bottom:8px">températures pneus</div>
        <div class="tyre-grid">
          <TyreWidget v-for="t in (d.tyres??defaultTyres)" :key="t.label" :tyre="t"/>
        </div>
        <div style="margin-top:10px;border-top:0.5px solid #2a2a2a;padding-top:8px">
          <div class="hl">compound</div>
          <div class="sv">{{ d.tyre_compound||'---' }}</div>
        </div>
      </div>
    </div>

    <!-- Graphique vitesse -->
    <div class="panel chart-panel">
      <div class="hl" style="margin-bottom:6px">vitesse · historique temps réel</div>
      <canvas ref="chartCanvas" height="70"></canvas>
    </div>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { Chart, LineElement, PointElement, LinearScale, CategoryScale, Filler, LineController } from 'chart.js'
import RpmGauge   from './RpmGauge.vue'
import TyreWidget from './TyreWidget.vue'
import GpsMap     from './GpsMap.vue'

Chart.register(LineElement, PointElement, LinearScale, CategoryScale, Filler, LineController)

const d = ref({}), wsOk = ref(false), chartCanvas = ref(null)
let chart = null, ws = null
const MAX_PTS = 120

// ── Secteurs ──────────────────────────────────────────────────────────────────
const sectorTimes = ref([null, null, null])  // temps secteur tour actuel
const bestSectors = ref([null, null, null])  // meilleurs secteurs session
let prevSector = 0, prevLap = -1

// ── Micro-secteurs (30 segments) ─────────────────────────────────────────────
const microSpeeds     = ref(Array(30).fill(null))
const bestMicroSpeeds = ref(Array(30).fill(null))
let prevMicroIdx = -1

function microColor(i) {
  const cur  = microSpeeds.value[i]
  const best = bestMicroSpeeds.value[i]
  if (cur === null) return '#1a1a1a'
  if (best === null || cur >= best * 0.99) return '#7f77dd'  // violet = best
  if (cur >= best * 0.97) return '#3daa10'                   // vert = bon
  return '#d4900f'                                           // jaune = plus lent
}

// ── Affichage secteurs ────────────────────────────────────────────────────────
const sectorDisplay = computed(() => {
  return [0, 1, 2].map(i => {
    const time  = sectorTimes.value[i]
    const best  = bestSectors.value[i]
    const delta = (time !== null && best !== null) ? time - best : null
    return { time, delta }
  })
})

function sectorColor(i) {
  const s = sectorDisplay.value[i]
  if (s.time === null) return '#2a2a2a'
  if (s.delta === null) return '#e8e8e8'
  if (s.delta <= 0) return '#3daa10'
  if (s.delta < 200) return '#d4900f'
  return '#e03030'
}

// ── Stats ──────────────────────────────────────────────────────────────────────
const delta     = computed(() => (d.value.lap_ms ?? 0) - (d.value.best_lap_ms ?? 0))
const fuelPct   = computed(() => Math.min(100, ((d.value.fuel ?? 0) / 80) * 100))
const turboPct  = computed(() => Math.min(100, ((d.value.turbo ?? 0) / 3) * 100))
const steerStyle = computed(() => {
  const v = d.value.steer ?? 0
  const pct = Math.min(Math.abs(v) / 180 * 50, 50)
  return v >= 0 ? { left: '50%', width: pct + '%' } : { left: (50 - pct) + '%', width: pct + '%' }
})

const defaultTyres = [
  { label: 'FL', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
  { label: 'FR', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
  { label: 'RL', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
  { label: 'RR', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
]

function msToStr(ms) {
  if (!ms || ms <= 0) return '--:--.---'
  const s = Math.floor(ms / 1000), m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}.${String(ms % 1000).padStart(3, '0')}`
}

// ── Traitement des données WS ─────────────────────────────────────────────────
function processData(p) {
  // Reset au nouveau tour
  if (p.lap !== prevLap) {
    sectorTimes.value = [null, null, null]
    microSpeeds.value = Array(30).fill(null)
    prevSector = 0
    prevLap = p.lap
    prevMicroIdx = -1
  }

  // Détection changement de secteur
  const curSector = p.sector ?? 0
  if (curSector !== prevSector) {
    const t = p.last_sector_ms
    if (t && t > 0) {
      sectorTimes.value[prevSector] = t
      if (!bestSectors.value[prevSector] || t < bestSectors.value[prevSector]) {
        bestSectors.value[prevSector] = t
      }
    }
    prevSector = curSector
  }

  // Micro-secteurs : vitesse max par segment
  if (p.status === 'LIVE' && p.norm_pos != null) {
    const idx = Math.min(Math.floor(p.norm_pos * 30), 29)
    if (idx !== prevMicroIdx) {
      microSpeeds.value[idx] = p.speed ?? 0
      if (!bestMicroSpeeds.value[idx] || p.speed > bestMicroSpeeds.value[idx]) {
        bestMicroSpeeds.value[idx] = p.speed
      }
      prevMicroIdx = idx
    }
  }
}

// ── Chart ──────────────────────────────────────────────────────────────────────
function initChart() {
  chart = new Chart(chartCanvas.value, {
    type: 'line',
    data: {
      labels: Array(MAX_PTS).fill(''),
      datasets: [{ data: Array(MAX_PTS).fill(null), borderColor: '#e03030', borderWidth: 1.5, fill: true, backgroundColor: 'rgba(224,48,48,0.08)', pointRadius: 0, tension: 0.3 }]
    },
    options: {
      animation: false, responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { display: false },
        y: { min: 0, max: 350, grid: { color: 'rgba(255,255,255,0.04)' }, ticks: { color: '#555', font: { family: 'Courier New', size: 10 }, maxTicksLimit: 5 } }
      }
    }
  })
}

function updateChart(speed) {
  if (!chart) return
  const data = chart.data.datasets[0].data
  data.push(speed)
  if (data.length > MAX_PTS) data.shift()
  chart.update('none')
}

// ── WebSocket ──────────────────────────────────────────────────────────────────
function connect() {
  ws = new WebSocket(`ws://${window.location.hostname}:8000/ws`)
  ws.onopen  = () => { wsOk.value = true }
  ws.onclose = () => { wsOk.value = false; setTimeout(connect, 2000) }
  ws.onerror = () => { wsOk.value = false }
  ws.onmessage = (e) => {
    const p = JSON.parse(e.data)
    d.value = p
    processData(p)
    if (p.status === 'LIVE') updateChart(p.speed ?? 0)
  }
}

onMounted(() => { initChart(); connect() })
onUnmounted(() => { ws?.close(); chart?.destroy() })
</script>

<style scoped>
.dash { display: flex; flex-direction: column; gap: 8px; }

/* Header */
.header { display: flex; align-items: stretch; background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; overflow: hidden; }
.hi { padding: 6px 12px; border-right: 0.5px solid #2a2a2a; display: flex; flex-direction: column; gap: 1px; }
.hi:last-child { border-right: none; }
.hi.live { border-left: 2px solid #e03030; }
.hi.ok .hv { color: #3daa10; } .hi.err .hv { color: #e03030; }
.hl { font-size: 10px; color: #555; } .hv { font-size: 13px; font-weight: 500; } .hv.big { font-size: 17px; }

/* Micro-secteurs */
.micro-strip {
  display: flex;
  height: 12px;
  border-radius: 4px;
  overflow: hidden;
  gap: 1px;
  background: #0a0a0a;
  position: relative;
}
.micro-cell { flex: 1; border-radius: 1px; transition: background 0.3s; }
.sector-mark {
  position: absolute;
  top: -1px;
  transform: translateX(-50%);
  font-size: 7px;
  color: #444;
  letter-spacing: 0.5px;
}

/* Couleurs */
.red { color: #e03030; } .green { color: #3daa10; } .amber { color: #d4900f; } .purple { color: #7f77dd; } .muted { color: #555; }

/* Layout */
.main { display: grid; grid-template-columns: 310px 1fr 170px; gap: 8px; align-items: start; }
.left-col { display: flex; flex-direction: column; gap: 8px; }
.panel { background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; padding: 10px 12px; }

/* Bars */
.bars { width: 100%; display: flex; flex-direction: column; gap: 6px; margin-top: 6px; }
.bar-row, .ir { display: flex; align-items: center; gap: 6px; }
.w50 { min-width: 50px; }
.track { flex: 1; height: 4px; background: #1e1e1e; border-radius: 2px; overflow: hidden; position: relative; }
.fill { height: 100%; border-radius: 2px; transition: width 0.05s; }
.fill.green { background: #3daa10; } .fill.red { background: #e03030; } .fill.amber { background: #d4900f; } .fill.purple { background: #7f77dd; }
.bv { font-size: 10px; color: #555; min-width: 36px; text-align: right; }

/* Centre */
.center { display: flex; flex-direction: column; gap: 10px; }
.speed-row { display: flex; align-items: flex-end; gap: 12px; }
.speed { font-size: 72px; line-height: 1; font-weight: 500; letter-spacing: -3px; }
.sline { width: 72px; height: 2px; background: #e03030; margin: 4px 0; }
.gear { font-size: 60px; line-height: 1; font-weight: 500; color: #e03030; padding: 4px 16px; border: 0.5px solid #2a2a2a; border-radius: 8px; transition: background 0.1s; }
.gear.brk { background: rgba(224,48,48,0.15); } .gear.thr { background: rgba(61,170,16,0.12); }
.mini { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 14px; flex: 1; }
.mini div { display: flex; flex-direction: column; } .sv { font-size: 13px; font-weight: 500; }
.inputs { display: flex; flex-direction: column; gap: 5px; padding-top: 8px; border-top: 0.5px solid #2a2a2a; }
.st { position: relative; } .sc { position: absolute; left: 50%; top: 0; width: 0.5px; height: 100%; background: #333; }
.sf { position: absolute; top: 0; height: 100%; background: #d4900f; border-radius: 2px; }

/* Secteurs */
.sectors { display: grid; grid-template-columns: repeat(4, 1fr); gap: 6px; padding-top: 8px; border-top: 0.5px solid #2a2a2a; }
.sec { border-left: 2px solid #2a2a2a; padding: 5px 8px; background: #0f0f0f; border-radius: 0 6px 6px 0; transition: border-left-color 0.3s; }
.sec.active { background: #141414; }
.sec.total { border-left-color: #7f77dd; }
.sec-top { display: flex; justify-content: space-between; align-items: center; }
.sec-delta { font-size: 9px; font-weight: 600; }
.sec-best { font-size: 9px; color: #444; margin-top: 2px; }

/* Pneus */
.tyre-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }

/* Chart */
.chart-panel {}
</style>
