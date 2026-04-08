<template>
  <nav class="nav">
    <span class="logo">TELEMETRY<span class="logo-accent">RACING</span></span>
    <div class="links">
      <router-link to="/"          class="link" active-class="active" exact>DASHBOARD</router-link>
      <router-link to="/global"    class="link" active-class="active">GLOBAL</router-link>
      <router-link to="/telemetry" class="link" active-class="active">TELEMETRY</router-link>
    </div>
    <div class="status">
      <span class="dot" :class="wsOk ? 'live' : 'off'"></span>
      <span class="status-txt">{{ wsOk ? 'LIVE' : 'OFF' }}</span>
      <span class="track-info" v-if="track">{{ track }}</span>
    </div>
  </nav>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'

const wsOk = ref(false)
const track = ref('')
let ws = null

function connect() {
  ws = new WebSocket(`ws://${window.location.hostname}:8000/ws`)
  ws.onopen    = () => { wsOk.value = true }
  ws.onclose   = () => { wsOk.value = false; setTimeout(connect, 2000) }
  ws.onerror   = () => { wsOk.value = false }
  ws.onmessage = (e) => {
    const d = JSON.parse(e.data)
    track.value = d.track || ''
  }
}

onMounted(connect)
onUnmounted(() => ws?.close())
</script>

<style scoped>
.nav {
  position: fixed;
  top: 0; left: 0; right: 0;
  height: var(--nav-h);
  background: #0d0d0d;
  border-bottom: 1px solid #2a2a2a;
  display: flex;
  align-items: center;
  padding: 0 16px;
  gap: 24px;
  z-index: 100;
}
.logo {
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 2px;
  color: #e8e8e8;
}
.logo-accent { color: var(--red); }
.links { display: flex; gap: 2px; flex: 1; }
.link {
  padding: 4px 12px;
  font-size: 10px;
  letter-spacing: 1.5px;
  color: var(--muted);
  text-decoration: none;
  border-radius: 4px;
  transition: color 0.15s, background 0.15s;
}
.link:hover { color: var(--text); }
.link.active {
  color: var(--text);
  background: #1a1a1a;
  border-bottom: 2px solid var(--red);
}
.status { display: flex; align-items: center; gap: 6px; }
.dot {
  width: 6px; height: 6px;
  border-radius: 50%;
}
.dot.live { background: var(--green); box-shadow: 0 0 6px var(--green); }
.dot.off  { background: var(--muted); }
.status-txt { font-size: 10px; letter-spacing: 1px; }
.track-info { font-size: 10px; color: var(--muted); margin-left: 8px; }
</style>
