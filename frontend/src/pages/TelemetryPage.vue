<template>
  <div class="telem-page">

    <!-- Sélecteurs -->
    <div class="selectors panel">
      <div class="sel-group">
        <label class="sl">session</label>
        <select v-model="selectedSessionId" @change="onSessionChange" class="sel">
          <option value="">-- sélectionner --</option>
          <option v-for="s in sessions" :key="s.id" :value="s.id">
            {{ formatDate(s.started_at) }} · {{ s.track }} · {{ s.car }}
          </option>
        </select>
      </div>
      <div class="sel-group">
        <label class="sl">tour</label>
        <select v-model="selectedLapId" @change="loadTelemetry" class="sel" :disabled="!laps.length">
          <option value="">-- sélectionner --</option>
          <option v-for="l in laps" :key="l.id" :value="l.id">
            Tour {{ l.lap_number }} · {{ msToStr(l.lap_time_ms) }} · {{ l.tyre_compound || '?' }}
          </option>
        </select>
      </div>
      <div class="sel-group" v-if="lapInfo">
        <label class="sl">temps</label>
        <span class="sv purple">{{ msToStr(lapInfo?.lap_time_ms) }}</span>
      </div>
      <div class="sel-group" v-if="lapInfo">
        <label class="sl">S1 / S2 / S3</label>
        <span class="sv">{{ msToStr(lapInfo?.s1_ms) }} / {{ msToStr(lapInfo?.s2_ms) }} / {{ msToStr(lapInfo?.s3_ms) }}</span>
      </div>
    </div>

    <div v-if="loading" class="loading">Chargement des données…</div>

    <div v-if="telem.length" class="charts">

      <!-- Vitesse + Throttle/Brake overlay -->
      <div class="panel chart-wrap">
        <div class="chart-title">vitesse · throttle · brake</div>
        <canvas ref="speedCanvas" height="100"></canvas>
      </div>

      <!-- RPM -->
      <div class="panel chart-wrap">
        <div class="chart-title">régime moteur (RPM)</div>
        <canvas ref="rpmCanvas" height="80"></canvas>
      </div>

      <!-- G-Forces -->
      <div class="panel chart-wrap">
        <div class="chart-title">G-Forces · latéral (amber) · longitudinal (red)</div>
        <canvas ref="gCanvas" height="80"></canvas>
      </div>

      <!-- Steering -->
      <div class="panel chart-wrap">
        <div class="chart-title">direction (°)</div>
        <canvas ref="steerCanvas" height="60"></canvas>
      </div>

    </div>

    <div v-else-if="!loading" class="empty">Sélectionne une session et un tour pour afficher la télémétrie.</div>

  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted, nextTick } from 'vue'
import {
  Chart, LineElement, PointElement, LinearScale, CategoryScale,
  Filler, LineController, Legend, Tooltip
} from 'chart.js'

Chart.register(LineElement, PointElement, LinearScale, CategoryScale, Filler, LineController, Legend, Tooltip)

const sessions        = ref([])
const laps            = ref([])
const telem           = ref([])
const selectedSessionId = ref('')
const selectedLapId   = ref('')
const loading         = ref(false)

const speedCanvas  = ref(null)
const rpmCanvas    = ref(null)
const gCanvas      = ref(null)
const steerCanvas  = ref(null)

let charts = []

const lapInfo = ref(null)

function msToStr(ms) {
  if (!ms || ms <= 0) return '--:--.---'
  const s = Math.floor(ms / 1000), m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}.${String(ms % 1000).padStart(3, '0')}`
}

function formatDate(iso) {
  if (!iso) return '--'
  return new Date(iso).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

const chartDefaults = {
  animation: false,
  responsive: true,
  maintainAspectRatio: false,
  plugins: { legend: { display: true, labels: { color: '#555', font: { family: 'Courier New', size: 9 }, boxWidth: 10 } }, tooltip: { enabled: false } },
  elements: { point: { radius: 0 } },
}

function gridColor() { return 'rgba(255,255,255,0.04)' }
function tickCfg() { return { color: '#555', font: { family: 'Courier New', size: 9 }, maxTicksLimit: 5 } }
function makeScale(min, max) {
  return { min, max, grid: { color: gridColor() }, ticks: tickCfg() }
}

function destroyCharts() {
  charts.forEach(c => c.destroy())
  charts = []
}

async function buildCharts() {
  await nextTick()
  destroyCharts()
  const labels = telem.value.map(p => (p.t_ms / 1000).toFixed(1))

  // ── Speed + Throttle + Brake ──
  charts.push(new Chart(speedCanvas.value, {
    type: 'line',
    data: {
      labels,
      datasets: [
        { label: 'vitesse km/h', data: telem.value.map(p => p.speed),    borderColor: '#e03030', borderWidth: 1.5, fill: false, tension: 0.2, yAxisID: 'ySpeed' },
        { label: 'throttle %',   data: telem.value.map(p => p.throttle * 100), borderColor: '#3daa10', borderWidth: 1,   fill: true,  backgroundColor: 'rgba(61,170,16,0.07)', tension: 0.2, yAxisID: 'yPct' },
        { label: 'brake %',      data: telem.value.map(p => p.brake * 100),    borderColor: '#ff6644', borderWidth: 1,   fill: true,  backgroundColor: 'rgba(255,102,68,0.07)', tension: 0.2, yAxisID: 'yPct' },
      ]
    },
    options: {
      ...chartDefaults,
      scales: {
        x: { display: false },
        ySpeed: { ...makeScale(0, 350), position: 'left',  title: { display: true, text: 'km/h', color: '#555', font: { size: 9 } } },
        yPct:   { ...makeScale(0, 100), position: 'right', grid: { display: false }, ticks: tickCfg() },
      }
    }
  }))

  // ── RPM ──
  charts.push(new Chart(rpmCanvas.value, {
    type: 'line',
    data: {
      labels,
      datasets: [{ label: 'RPM', data: telem.value.map(p => p.rpm), borderColor: '#7f77dd', borderWidth: 1.5, fill: true, backgroundColor: 'rgba(127,119,221,0.07)', tension: 0.2 }]
    },
    options: { ...chartDefaults, scales: { x: { display: false }, y: makeScale(0, 10000) } }
  }))

  // ── G-Forces ──
  charts.push(new Chart(gCanvas.value, {
    type: 'line',
    data: {
      labels,
      datasets: [
        { label: 'G-lat',  data: telem.value.map(p => p.g_lat), borderColor: '#d4900f', borderWidth: 1.2, fill: false, tension: 0.2 },
        { label: 'G-lon',  data: telem.value.map(p => p.g_lon), borderColor: '#e03030', borderWidth: 1.2, fill: false, tension: 0.2 },
      ]
    },
    options: { ...chartDefaults, scales: { x: { display: false }, y: makeScale(-4, 4) } }
  }))

  // ── Direction ──
  charts.push(new Chart(steerCanvas.value, {
    type: 'line',
    data: {
      labels,
      datasets: [{ label: 'steer °', data: telem.value.map(p => p.steer), borderColor: '#00b4cc', borderWidth: 1.2, fill: false, tension: 0.2 }]
    },
    options: { ...chartDefaults, scales: { x: { display: false }, y: makeScale(-180, 180) } }
  }))
}

async function onSessionChange() {
  laps.value = []
  selectedLapId.value = ''
  lapInfo.value = null
  telem.value = []
  destroyCharts()
  if (!selectedSessionId.value) return
  try {
    const r = await fetch(`/sessions/${selectedSessionId.value}/laps`)
    laps.value = await r.json()
  } catch {}
}

async function loadTelemetry() {
  if (!selectedLapId.value) return
  lapInfo.value = laps.value.find(l => l.id === parseInt(selectedLapId.value)) ?? null
  loading.value = true
  telem.value = []
  destroyCharts()
  try {
    const r = await fetch(`/laps/${selectedLapId.value}/telemetry`)
    telem.value = await r.json()
    if (telem.value.length) buildCharts()
  } catch {}
  loading.value = false
}

onMounted(async () => {
  try {
    const r = await fetch('/sessions')
    sessions.value = await r.json()
  } catch {}
})

onUnmounted(destroyCharts)
</script>

<style scoped>
.telem-page { display: flex; flex-direction: column; gap: 8px; }
.panel { background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; padding: 12px; }

/* Sélecteurs */
.selectors { display: flex; align-items: flex-end; gap: 20px; flex-wrap: wrap; }
.sel-group { display: flex; flex-direction: column; gap: 4px; }
.sl { font-size: 9px; color: #555; letter-spacing: 1px; }
.sv { font-size: 13px; font-weight: 500; }
.sel {
  background: #1a1a1a;
  border: 0.5px solid #3a3a3a;
  color: #e8e8e8;
  font-family: 'Courier New', monospace;
  font-size: 11px;
  padding: 4px 8px;
  border-radius: 4px;
  min-width: 220px;
  outline: none;
}
.sel:focus { border-color: #e03030; }
.sel:disabled { color: #444; }

/* Charts */
.charts { display: flex; flex-direction: column; gap: 8px; }
.chart-wrap { }
.chart-title { font-size: 9px; color: #555; letter-spacing: 1px; margin-bottom: 8px; }

.loading { font-size: 11px; color: #555; padding: 20px; text-align: center; }
.empty   { font-size: 11px; color: #333; padding: 30px; text-align: center; }
.purple { color: #7f77dd; }
</style>
