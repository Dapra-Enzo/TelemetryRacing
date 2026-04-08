<template>
  <div class="global">

    <!-- Carte voiture -->
    <div class="top-row">
      <div class="panel car-panel">
        <div class="car-info">
          <div class="car-name">{{ d.car || '---' }}</div>
          <div class="car-sub">{{ d.player || '---' }} · {{ d.track || '---' }}</div>
        </div>
        <!-- Silhouette voiture SVG générique -->
        <svg class="car-svg" viewBox="0 0 400 120" xmlns="http://www.w3.org/2000/svg">
          <defs>
            <linearGradient id="carGrad" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%"   stop-color="#1a1a1a"/>
              <stop offset="50%"  stop-color="#2a2a2a"/>
              <stop offset="100%" stop-color="#1a1a1a"/>
            </linearGradient>
          </defs>
          <!-- Carrosserie principale -->
          <path d="M 40 75 Q 55 78 70 78 L 330 78 Q 345 78 360 75 L 370 65 Q 355 60 340 58 L 280 40 Q 260 28 230 26 L 170 26 Q 140 28 120 40 L 60 58 Q 45 60 30 65 Z"
            fill="url(#carGrad)" stroke="#e03030" stroke-width="1.5"/>
          <!-- Cockpit -->
          <path d="M 165 26 Q 180 14 200 12 Q 220 14 235 26 Z"
            fill="#111" stroke="#333" stroke-width="1"/>
          <!-- Aile avant -->
          <path d="M 20 70 L 55 65 L 55 72 L 20 78 Z"
            fill="#1e1e1e" stroke="#e03030" stroke-width="1"/>
          <path d="M 10 68 L 22 68 L 22 80 L 10 80 Z"
            fill="#2a2a2a" stroke="#333" stroke-width="0.5"/>
          <!-- Aile arrière -->
          <path d="M 345 62 L 380 62 L 380 68 L 345 68 Z"
            fill="#1e1e1e" stroke="#e03030" stroke-width="1"/>
          <path d="M 378 60 L 392 60 L 392 70 L 378 70 Z"
            fill="#2a2a2a" stroke="#333" stroke-width="0.5"/>
          <!-- Roues avant -->
          <ellipse cx="80"  cy="80" rx="18" ry="12" fill="#111" stroke="#444" stroke-width="1.5"/>
          <ellipse cx="80"  cy="80" rx="8"  ry="6"  fill="#1e1e1e" stroke="#555" stroke-width="1"/>
          <!-- Roues arrière -->
          <ellipse cx="315" cy="80" rx="20" ry="13" fill="#111" stroke="#444" stroke-width="1.5"/>
          <ellipse cx="315" cy="80" rx="9"  ry="7"  fill="#1e1e1e" stroke="#555" stroke-width="1"/>
          <!-- DRS indicator -->
          <rect v-if="d.drs" x="342" y="56" width="40" height="4" rx="2" fill="#3daa10" opacity="0.9"/>
          <!-- Ligne de détail -->
          <line x1="90" y1="52" x2="310" y2="52" stroke="#e03030" stroke-width="0.5" opacity="0.4"/>
        </svg>
      </div>

      <!-- Stats live -->
      <div class="panel stats-panel">
        <div class="stat-grid">
          <div class="stat-item">
            <span class="sl">vitesse</span>
            <span class="sv big red">{{ Math.round(d.speed ?? 0) }}</span>
            <span class="sl">km/h</span>
          </div>
          <div class="stat-item">
            <span class="sl">RPM</span>
            <span class="sv big">{{ d.rpms ?? 0 }}</span>
            <span class="sl">/ {{ d.max_rpm ?? 9000 }}</span>
          </div>
          <div class="stat-item">
            <span class="sl">rapport</span>
            <span class="sv big red">{{ d.gear ?? 'N' }}</span>
          </div>
          <div class="stat-item">
            <span class="sl">best lap</span>
            <span class="sv purple">{{ msToStr(d.best_lap_ms) }}</span>
          </div>
          <div class="stat-item">
            <span class="sl">lap actuel</span>
            <span class="sv">{{ msToStr(d.lap_ms) }}</span>
          </div>
          <div class="stat-item">
            <span class="sl">tour n°</span>
            <span class="sv">{{ d.lap ?? '--' }}</span>
          </div>
          <div class="stat-item">
            <span class="sl">compound</span>
            <span class="sv amber">{{ d.tyre_compound || '---' }}</span>
          </div>
          <div class="stat-item">
            <span class="sl">fuel</span>
            <span class="sv">{{ d.fuel ?? 0 }} L</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Sessions récentes depuis DB -->
    <div class="panel">
      <div class="section-title">sessions récentes</div>
      <div v-if="sessions.length === 0" class="empty">Aucune session enregistrée</div>
      <table v-else class="session-table">
        <thead>
          <tr>
            <th>date</th><th>circuit</th><th>voiture</th><th>pilote</th><th>tours</th><th>best</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in sessions" :key="s.id" @click="selectedSession = s" :class="{ selected: selectedSession?.id === s.id }">
            <td>{{ formatDate(s.started_at) }}</td>
            <td>{{ s.track }}</td>
            <td>{{ s.car }}</td>
            <td>{{ s.player }}</td>
            <td>{{ s.lap_count }}</td>
            <td class="purple">{{ msToStr(s.best_lap_ms) }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Tours de la session sélectionnée -->
    <div class="panel" v-if="selectedSession">
      <div class="section-title">tours · {{ selectedSession.track }} · {{ selectedSession.car }}</div>
      <div v-if="laps.length === 0" class="empty">Chargement…</div>
      <table v-else class="lap-table">
        <thead>
          <tr><th>tour</th><th>temps</th><th>S1</th><th>S2</th><th>S3</th><th>compound</th></tr>
        </thead>
        <tbody>
          <tr v-for="l in laps" :key="l.id" :class="{ best: l.lap_time_ms === bestLapMs }">
            <td>{{ l.lap_number }}</td>
            <td :class="l.lap_time_ms === bestLapMs ? 'purple' : ''">{{ msToStr(l.lap_time_ms) }}</td>
            <td>{{ msToStr(l.s1_ms) }}</td>
            <td>{{ msToStr(l.s2_ms) }}</td>
            <td>{{ msToStr(l.s3_ms) }}</td>
            <td class="amber">{{ l.tyre_compound || '---' }}</td>
          </tr>
        </tbody>
      </table>
    </div>

  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'

const d = ref({})
const sessions = ref([])
const selectedSession = ref(null)
const laps = ref([])
let ws = null

const bestLapMs = ref(null)

function msToStr(ms) {
  if (!ms || ms <= 0) return '--:--.---'
  const s = Math.floor(ms / 1000), m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}.${String(ms % 1000).padStart(3, '0')}`
}

function formatDate(iso) {
  if (!iso) return '--'
  return new Date(iso).toLocaleString('fr-FR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })
}

async function fetchSessions() {
  try {
    const r = await fetch('/sessions')
    sessions.value = await r.json()
  } catch {}
}

watch(selectedSession, async (s) => {
  if (!s) return
  laps.value = []
  try {
    const r = await fetch(`/sessions/${s.id}/laps`)
    laps.value = await r.json()
    bestLapMs.value = laps.value.reduce((min, l) => (!min || l.lap_time_ms < min ? l.lap_time_ms : min), null)
  } catch {}
})

function connect() {
  ws = new WebSocket(`ws://${window.location.hostname}:8000/ws`)
  ws.onmessage = (e) => { d.value = JSON.parse(e.data) }
  ws.onclose   = () => setTimeout(connect, 2000)
}

onMounted(() => { connect(); fetchSessions() })
onUnmounted(() => ws?.close())
</script>

<style scoped>
.global { display: flex; flex-direction: column; gap: 8px; }
.top-row { display: grid; grid-template-columns: 1fr 280px; gap: 8px; }
.panel { background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; padding: 12px; }

/* Voiture */
.car-panel { display: flex; flex-direction: column; gap: 10px; }
.car-info { display: flex; align-items: baseline; gap: 12px; }
.car-name { font-size: 20px; font-weight: 600; color: #e8e8e8; letter-spacing: 1px; }
.car-sub  { font-size: 10px; color: #555; }
.car-svg  { width: 100%; max-height: 100px; }

/* Stats */
.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
.stat-item { display: flex; flex-direction: column; gap: 2px; }
.sl { font-size: 9px; color: #555; letter-spacing: 1px; }
.sv { font-size: 14px; font-weight: 500; }
.sv.big { font-size: 26px; font-weight: 600; line-height: 1; }
.red { color: #e03030; } .purple { color: #7f77dd; } .amber { color: #d4900f; }

/* Sections */
.section-title { font-size: 10px; color: #555; letter-spacing: 1.5px; margin-bottom: 10px; }
.empty { font-size: 11px; color: #333; padding: 12px 0; }

/* Tables */
.session-table, .lap-table { width: 100%; border-collapse: collapse; font-size: 11px; }
th { text-align: left; color: #555; font-size: 9px; letter-spacing: 1px; padding: 4px 8px; border-bottom: 0.5px solid #2a2a2a; }
td { padding: 5px 8px; border-bottom: 0.5px solid #161616; color: #aaa; }
tr:hover td { background: #161616; cursor: pointer; }
tr.selected td { background: #1a1a1a; color: #e8e8e8; }
tr.best td { background: rgba(127,119,221,0.05); }
</style>
