<template>
  <div class="dash">

    <!-- ── En-tête : informations session et temps au tour ──────────────────── -->
    <div class="header">
      <div class="hi"><span class="hl">driver</span><span class="hv">{{ d.player||'---' }}</span></div>
      <div class="hi"><span class="hl">car</span><span class="hv">{{ d.car||'---' }}</span></div>
      <div class="hi"><span class="hl">circuit</span><span class="hv">{{ d.track||'---' }}</span></div>
      <div class="hi"><span class="hl">mode</span><span class="hv">{{ d.is_online?'ONLINE':'OFFLINE' }}</span></div>
      <!-- Temps du tour en cours — bordure rouge pour le mettre en avant -->
      <div class="hi live"><span class="hl">tour actuel</span><span class="hv big">{{ msToStr(d.lap_ms) }}</span></div>
      <!-- Delta par rapport au meilleur tour : rouge si plus lent, vert si plus rapide -->
      <div class="hi"><span class="hl">delta</span><span class="hv" :class="delta>=0?'red':'green'">{{ delta>=0?'+':'' }}{{ (delta/1000).toFixed(3) }}s</span></div>
      <div class="hi"><span class="hl">best</span><span class="hv purple">{{ msToStr(d.best_lap_ms) }}</span></div>
      <div class="hi"><span class="hl">lap</span><span class="hv">{{ d.lap??'--' }}</span></div>
      <!-- Indicateur d'état de la connexion WebSocket -->
      <div class="hi" :class="wsOk?'ok':'err'"><span class="hl">ws</span><span class="hv">{{ wsOk?'LIVE':'OFF' }}</span></div>
    </div>

    <!-- ── Bande micro-secteurs : 30 segments colorés par performance ─────── -->
    <!-- violet=meilleur temps session, vert=bon, jaune=plus lent que le best -->
    <div class="micro-strip" title="Micro-secteurs (30 segments) — violet=best, vert=bon, jaune=plus lent">
      <div
        v-for="i in 30" :key="i"
        class="micro-cell"
        :style="{ background: microColor(i-1) }"
        :title="`Seg ${i}`"
      ></div>
      <!-- Marqueurs visuels de séparation des secteurs S1/S2/S3 -->
      <div class="sector-mark" style="left: 33.3%">S2</div>
      <div class="sector-mark" style="left: 66.6%">S3</div>
    </div>

    <div class="main">
      <!-- ── Colonne gauche : jauge RPM + carte GPS ──────────────────────── -->
      <div class="left-col">
        <div class="panel">
          <!-- Jauge RPM avec rapport de boîte intégré -->
          <RpmGauge :rpm="d.rpms??0" :max-rpm="d.max_rpm??9000" :gear="d.gear??'N'"/>
          <!-- Barres de carburant et de pression turbo -->
          <div class="bars">
            <div class="bar-row"><span class="hl">fuel</span><div class="track"><div class="fill amber" :style="{width:fuelPct+'%'}"></div></div><span class="bv">{{ d.fuel??0 }}L</span></div>
            <div class="bar-row"><span class="hl">turbo</span><div class="track"><div class="fill purple" :style="{width:turboPct+'%'}"></div></div><span class="bv">{{ d.turbo??0 }}</span></div>
          </div>
        </div>
        <!-- Carte GPS avec tracé du circuit colorié par vitesse -->
        <GpsMap :pos-x="d.pos_x??0" :pos-z="d.pos_z??0" :speed="d.speed??0" :lap="d.lap??0" :track-name="d.track??'---'" :status="d.status??'OFF'"/>
      </div>

      <!-- ── Colonne centrale : vitesse, entrées pilote, secteurs ───────────── -->
      <div class="panel center">
        <div class="speed-row">
          <div>
            <div class="hl">vitesse</div>
            <!-- Affichage grande vitesse arrondie -->
            <div class="speed">{{ Math.round(d.speed??0) }}</div>
            <div class="sline"></div>
            <div class="hl">km/h</div>
          </div>
          <!-- Rapport de boîte : fond rouge si frein, fond vert si accélération -->
          <div class="gear" :class="d.brake>0.05?'brk':d.throttle>0.05?'thr':''">{{ d.gear??'N' }}</div>
          <!-- Mini tableau : forces G, météo, DRS -->
          <div class="mini">
            <div><span class="hl">G-lat</span><span class="sv amber">{{ d.g_lat?.toFixed(2)??'0.00' }}g</span></div>
            <div><span class="hl">G-lon</span><span class="sv red">{{ d.g_lon?.toFixed(2)??'0.00' }}g</span></div>
            <div><span class="hl">air</span><span class="sv">{{ d.air_temp??'--' }}°</span></div>
            <div><span class="hl">piste</span><span class="sv">{{ d.road_temp??'--' }}°</span></div>
            <div><span class="hl">grip</span><span class="sv">{{ d.grip??'--' }}</span></div>
            <div><span class="hl">DRS</span><span class="sv" :class="d.drs?'green':'muted'">{{ d.drs?'ON':'OFF' }}</span></div>
          </div>
        </div>

        <!-- Barres d'entrées pilote : gaz / frein / volant -->
        <div class="inputs">
          <div class="ir"><span class="hl w50">throttle</span><div class="track"><div class="fill green" :style="{width:((d.throttle??0)*100)+'%'}"></div></div><span class="bv">{{ Math.round((d.throttle??0)*100) }}%</span></div>
          <div class="ir"><span class="hl w50">brake</span><div class="track"><div class="fill red" :style="{width:((d.brake??0)*100)+'%'}"></div></div><span class="bv">{{ Math.round((d.brake??0)*100) }}%</span></div>
          <!-- Barre de volant centrée : le trait au milieu représente le centre (droit) -->
          <div class="ir"><span class="hl w50">steering</span><div class="track st"><div class="sc"></div><div class="fill amber sf" :style="steerStyle"></div></div><span class="bv">{{ d.steer?.toFixed(1)??'0.0' }}°</span></div>
        </div>

        <!-- ── Secteurs S1/S2/S3 + total ─────────────────────────────────── -->
        <!-- Chaque secteur affiche son temps, le delta vs best et le meilleur de la session -->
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
              <!-- Delta positif = plus lent que le meilleur (rouge), négatif = plus rapide (vert) -->
              <span class="sec-delta" v-if="s.delta !== null" :class="s.delta <= 0 ? 'green' : 'red'">
                {{ s.delta > 0 ? '+' : '' }}{{ (s.delta/1000).toFixed(3) }}
              </span>
            </div>
            <div class="sv" :style="{ color: sectorColor(i) }">{{ msToStr(s.time) }}</div>
            <div class="sec-best" v-if="bestSectors[i]">best {{ msToStr(bestSectors[i]) }}</div>
          </div>
          <!-- Total du tour en cours -->
          <div class="sec total">
            <div class="hl">total</div>
            <div class="sv purple">{{ msToStr(d.lap_ms) }}</div>
          </div>
        </div>
      </div>

      <!-- ── Colonne droite : températures et état des pneus ─────────────── -->
      <div class="panel">
        <div class="hl" style="margin-bottom:8px">températures pneus</div>
        <!-- Grille 2x2 des 4 pneus (FL/FR/RL/RR) avec heatmap et usure -->
        <div class="tyre-grid">
          <TyreWidget v-for="t in (d.tyres??defaultTyres)" :key="t.label" :tyre="t"/>
        </div>
        <!-- Composé de pneu actuel (soft/medium/hard/etc.) -->
        <div style="margin-top:10px;border-top:0.5px solid #2a2a2a;padding-top:8px">
          <div class="hl">compound</div>
          <div class="sv">{{ d.tyre_compound||'---' }}</div>
        </div>
      </div>
    </div>

    <!-- ── Graphique vitesse en temps réel ───────────────────────────────── -->
    <div class="panel chart-panel">
      <div class="hl" style="margin-bottom:6px">vitesse · historique temps réel</div>
      <!-- Canvas Chart.js — affiche les 120 derniers points de vitesse -->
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

// Enregistrement des composants Chart.js nécessaires (tree-shaking manuel)
Chart.register(LineElement, PointElement, LinearScale, CategoryScale, Filler, LineController)

// ── État réactif principal ────────────────────────────────────────────────────
const d           = ref({})        // Dernière trame de données reçue via WebSocket
const wsOk        = ref(false)     // État de la connexion WebSocket
const chartCanvas = ref(null)      // Référence au canvas du graphique vitesse
let chart = null                   // Instance Chart.js
let ws    = null                   // Instance WebSocket
const MAX_PTS = 120                // Nombre maximum de points affichés sur le graphique (~6 secondes à 20fps)

// ── Gestion des secteurs ──────────────────────────────────────────────────────
const sectorTimes = ref([null, null, null])   // Temps des secteurs du tour en cours (en ms)
const bestSectors = ref([null, null, null])   // Meilleurs temps par secteur depuis le début de la session
let prevSector = 0   // Dernier secteur détecté (pour détecter le changement)
let prevLap    = -1  // Dernier numéro de tour traité (pour détecter le changement)

// ── Gestion des micro-secteurs (30 segments visuels) ─────────────────────────
const microSpeeds     = ref(Array(30).fill(null))  // Vitesse actuelle par segment (tour en cours)
const bestMicroSpeeds = ref(Array(30).fill(null))  // Meilleure vitesse par segment (session entière)
let prevMicroIdx = -1  // Dernier index de segment mis à jour

/**
 * Fonction qui retourne la couleur d'un segment de micro-secteur selon sa performance.
 * Compare la vitesse actuelle du segment avec le meilleur de la session :
 * - Violet (#7f77dd) : vitesse ≥ 99% du best → segment violet (meilleur ou quasi)
 * - Vert   (#3daa10) : vitesse ≥ 97% du best → bon segment
 * - Jaune  (#d4900f) : vitesse < 97% du best → segment perdu
 * - Gris foncé       : segment pas encore atteint dans ce tour
 */
function microColor(i) {
  const cur  = microSpeeds.value[i]
  const best = bestMicroSpeeds.value[i]
  if (cur === null) return '#1a1a1a'                        // Segment pas encore parcouru
  if (best === null || cur >= best * 0.99) return '#7f77dd' // Violet = meilleur temps
  if (cur >= best * 0.97) return '#3daa10'                  // Vert = bon
  return '#d4900f'                                          // Jaune = plus lent
}

/**
 * Propriété calculée qui retourne les données d'affichage pour chaque secteur.
 * Pour chaque secteur, retourne son temps et le delta par rapport au meilleur.
 * Delta positif = plus lent que le meilleur (affiché en rouge).
 * Delta négatif = plus rapide (affiché en vert) — nouveau record de secteur.
 */
const sectorDisplay = computed(() => {
  return [0, 1, 2].map(i => {
    const time  = sectorTimes.value[i]
    const best  = bestSectors.value[i]
    const delta = (time !== null && best !== null) ? time - best : null
    return { time, delta }
  })
})

/**
 * Fonction qui retourne la couleur de la bordure gauche d'un bloc secteur.
 * - Gris foncé : secteur pas encore parcouru ce tour
 * - Blanc      : secteur parcouru mais pas de référence de comparaison
 * - Vert       : delta ≤ 0 (égal ou meilleur que le best)
 * - Ambre      : delta < 200ms (légèrement plus lent)
 * - Rouge      : delta ≥ 200ms (nettement plus lent)
 */
function sectorColor(i) {
  const s = sectorDisplay.value[i]
  if (s.time === null)  return '#2a2a2a'  // Pas encore parcouru
  if (s.delta === null) return '#e8e8e8'  // Parcouru sans référence
  if (s.delta <= 0)     return '#3daa10'  // Meilleur ou égal
  if (s.delta < 200)    return '#d4900f'  // Légèrement plus lent
  return '#e03030'                        // Nettement plus lent
}

// ── Propriétés calculées pour les barres et indicateurs ──────────────────────

// Delta du tour en cours par rapport au meilleur tour (en ms, positif = plus lent)
const delta = computed(() => (d.value.lap_ms ?? 0) - (d.value.best_lap_ms ?? 0))

// Pourcentage de carburant restant (basé sur un réservoir de 80L)
const fuelPct = computed(() => Math.min(100, ((d.value.fuel ?? 0) / 80) * 100))

// Pourcentage de pression turbo (sur une plage de 0 à 3)
const turboPct = computed(() => Math.min(100, ((d.value.turbo ?? 0) / 3) * 100))

/**
 * Style CSS calculé pour la barre de direction.
 * La barre part du centre (50%) et s'étend vers la gauche ou la droite
 * selon le sens du braquage, proportionnellement à l'angle (max ±180°).
 */
const steerStyle = computed(() => {
  const v = d.value.steer ?? 0
  const pct = Math.min(Math.abs(v) / 180 * 50, 50)
  return v >= 0
    ? { left: '50%', width: pct + '%' }               // Braquage à droite
    : { left: (50 - pct) + '%', width: pct + '%' }    // Braquage à gauche
})

// Valeurs par défaut pour les pneus quand le jeu n'est pas démarré
const defaultTyres = [
  { label: 'FL', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
  { label: 'FR', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
  { label: 'RL', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
  { label: 'RR', temp_i: 0, temp_m: 0, temp_o: 0, pressure: 0, wear: 0, brake_t: 0 },
]

/**
 * Fonction qui convertit un temps en millisecondes vers le format m:ss.mmm.
 * Exemple : 95432 ms → "1:35.432"
 * Retourne '--:--.---' si la valeur est nulle ou négative.
 */
function msToStr(ms) {
  if (!ms || ms <= 0) return '--:--.---'
  const s = Math.floor(ms / 1000), m = Math.floor(s / 60)
  return `${m}:${String(s % 60).padStart(2, '0')}.${String(ms % 1000).padStart(3, '0')}`
}

// ── Traitement des données reçues via WebSocket ───────────────────────────────

/**
 * Fonction qui traite chaque trame de données reçue via WebSocket.
 * Gère la détection des changements de tour, de secteur et de micro-secteur,
 * et met à jour les états réactifs correspondants.
 */
function processData(p) {
  // ── Réinitialisation au début d'un nouveau tour ───────────────────────────
  if (p.lap !== prevLap) {
    sectorTimes.value = [null, null, null]  // Réinitialise les temps secteurs
    microSpeeds.value = Array(30).fill(null) // Réinitialise les micro-secteurs
    prevSector  = 0
    prevLap     = p.lap
    prevMicroIdx = -1
  }

  // ── Détection du changement de secteur ───────────────────────────────────
  // Quand le secteur change, on enregistre le temps du secteur précédent
  // et on met à jour le meilleur temps de secteur si c'est un record
  const curSector = p.sector ?? 0
  if (curSector !== prevSector) {
    const t = p.last_sector_ms
    if (t && t > 0) {
      sectorTimes.value[prevSector] = t
      // Mise à jour du meilleur temps de secteur si nouveau record
      if (!bestSectors.value[prevSector] || t < bestSectors.value[prevSector]) {
        bestSectors.value[prevSector] = t
      }
    }
    prevSector = curSector
  }

  // ── Mise à jour des micro-secteurs ───────────────────────────────────────
  // On divise le circuit en 30 segments via la position normalisée (0.0 → 1.0)
  // et on enregistre la vitesse max atteinte dans chaque segment
  if (p.status === 'LIVE' && p.norm_pos != null) {
    const idx = Math.min(Math.floor(p.norm_pos * 30), 29)
    if (idx !== prevMicroIdx) {
      microSpeeds.value[idx] = p.speed ?? 0
      // Mise à jour de la vitesse de référence pour ce segment si nouveau record
      if (!bestMicroSpeeds.value[idx] || p.speed > bestMicroSpeeds.value[idx]) {
        bestMicroSpeeds.value[idx] = p.speed
      }
      prevMicroIdx = idx
    }
  }
}

// ── Graphique vitesse (Chart.js) ──────────────────────────────────────────────

/**
 * Fonction qui initialise le graphique de vitesse en temps réel.
 * Utilise Chart.js avec une ligne rouge et un remplissage semi-transparent.
 * Les animations sont désactivées pour des mises à jour fluides à 20fps.
 * L'axe Y est fixé entre 0 et 350 km/h.
 */
function initChart() {
  chart = new Chart(chartCanvas.value, {
    type: 'line',
    data: {
      labels: Array(MAX_PTS).fill(''),  // Labels vides (l'axe X n'est pas affiché)
      datasets: [{
        data: Array(MAX_PTS).fill(null),
        borderColor: '#e03030',
        borderWidth: 1.5,
        fill: true,
        backgroundColor: 'rgba(224,48,48,0.08)',
        pointRadius: 0,    // Pas de points pour un rendu plus propre
        tension: 0.3,      // Légère courbe des segments
      }]
    },
    options: {
      animation: false,             // Désactivé pour des mises à jour temps réel fluides
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { display: false },      // Axe X masqué
        y: {
          min: 0, max: 350,         // Plage fixe 0-350 km/h
          grid: { color: 'rgba(255,255,255,0.04)' },
          ticks: { color: '#555', font: { family: 'Courier New', size: 10 }, maxTicksLimit: 5 }
        }
      }
    }
  })
}

/**
 * Fonction qui ajoute un point de vitesse au graphique et supprime le plus ancien.
 * Maintient une fenêtre glissante de MAX_PTS points (~6 secondes à 20fps).
 * Utilise le mode 'none' pour éviter toute animation lors de la mise à jour.
 */
function updateChart(speed) {
  if (!chart) return
  const data = chart.data.datasets[0].data
  data.push(speed)
  if (data.length > MAX_PTS) data.shift()  // Supprime le point le plus ancien
  chart.update('none')                      // Mise à jour sans animation
}

// ── Connexion WebSocket ───────────────────────────────────────────────────────

/**
 * Fonction qui établit la connexion WebSocket avec le serveur backend.
 * Se reconnecte automatiquement après 2 secondes en cas de déconnexion.
 * Met à jour wsOk pour afficher l'indicateur d'état dans l'en-tête.
 * À chaque message reçu :
 * - Met à jour les données réactives (d)
 * - Traite les secteurs et micro-secteurs via processData()
 * - Met à jour le graphique de vitesse si le jeu est en mode LIVE
 */
function connect() {
  ws = new WebSocket(`ws://${window.location.hostname}:8000/ws`)
  ws.onopen  = () => { wsOk.value = true }
  ws.onclose = () => { wsOk.value = false; setTimeout(connect, 2000) }  // Reconnexion auto
  ws.onerror = () => { wsOk.value = false }
  ws.onmessage = (e) => {
    const p = JSON.parse(e.data)
    d.value = p
    processData(p)
    // Mise à jour du graphique uniquement en session active
    if (p.status === 'LIVE') updateChart(p.speed ?? 0)
  }
}

// Initialisation du graphique et de la connexion WebSocket au montage du composant
onMounted(() => { initChart(); connect() })

// Nettoyage propre : fermeture du WebSocket et destruction du graphique
onUnmounted(() => { ws?.close(); chart?.destroy() })
</script>

<style scoped>
.dash { display: flex; flex-direction: column; gap: 8px; }

/* En-tête */
.header { display: flex; align-items: stretch; background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; overflow: hidden; }
.hi { padding: 6px 12px; border-right: 0.5px solid #2a2a2a; display: flex; flex-direction: column; gap: 1px; }
.hi:last-child { border-right: none; }
.hi.live { border-left: 2px solid #e03030; }
.hi.ok .hv { color: #3daa10; } .hi.err .hv { color: #e03030; }
.hl { font-size: 10px; color: #555; } .hv { font-size: 13px; font-weight: 500; } .hv.big { font-size: 17px; }

/* Bande micro-secteurs */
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

/* Layout principal en 3 colonnes */
.main { display: grid; grid-template-columns: 310px 1fr 170px; gap: 8px; align-items: start; }
.left-col { display: flex; flex-direction: column; gap: 8px; }
.panel { background: #111; border: 0.5px solid #2a2a2a; border-radius: 8px; padding: 10px 12px; }

/* Barres de progression */
.bars { width: 100%; display: flex; flex-direction: column; gap: 6px; margin-top: 6px; }
.bar-row, .ir { display: flex; align-items: center; gap: 6px; }
.w50 { min-width: 50px; }
.track { flex: 1; height: 4px; background: #1e1e1e; border-radius: 2px; overflow: hidden; position: relative; }
.fill { height: 100%; border-radius: 2px; transition: width 0.05s; }
.fill.green { background: #3daa10; } .fill.red { background: #e03030; } .fill.amber { background: #d4900f; } .fill.purple { background: #7f77dd; }
.bv { font-size: 10px; color: #555; min-width: 36px; text-align: right; }

/* Colonne centrale */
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

/* Grille des pneus */
.tyre-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; }

/* Graphique vitesse */
.chart-panel {}
</style>
