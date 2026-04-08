import os

files = {

# ── server.py ─────────────────────────────────────────────────────────────────
"server.py": '''import asyncio, json, mmap, ctypes
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

class Vec3(ctypes.Structure):
    _fields_ = [("x",ctypes.c_float),("y",ctypes.c_float),("z",ctypes.c_float)]

class ACPhysics(ctypes.Structure):
    _fields_ = [
        ("packetId",ctypes.c_int),("gas",ctypes.c_float),("brake",ctypes.c_float),
        ("fuel",ctypes.c_float),("gear",ctypes.c_int),("rpms",ctypes.c_int),
        ("steerAngle",ctypes.c_float),("speedKmh",ctypes.c_float),
        ("velocity",Vec3),("accG",Vec3),
        ("wheelSlip",ctypes.c_float*4),("wheelLoad",ctypes.c_float*4),
        ("wheelsPressure",ctypes.c_float*4),("wheelAngularSpeed",ctypes.c_float*4),
        ("tyreWear",ctypes.c_float*4),("tyreDirtyLevel",ctypes.c_float*4),
        ("tyreCoreTemperature",ctypes.c_float*4),("camberRAD",ctypes.c_float*4),
        ("suspensionTravel",ctypes.c_float*4),("drs",ctypes.c_float),
        ("tc",ctypes.c_float),("heading",ctypes.c_float),("pitch",ctypes.c_float),
        ("roll",ctypes.c_float),("cgHeight",ctypes.c_float),
        ("carDamage",ctypes.c_float*5),("numberOfTyresOut",ctypes.c_int),
        ("pitLimiterOn",ctypes.c_int),("abs",ctypes.c_float),
        ("kersCharge",ctypes.c_float),("kersInput",ctypes.c_float),
        ("autoShifterOn",ctypes.c_int),("rideHeight",ctypes.c_float*2),
        ("turboBoost",ctypes.c_float),("ballast",ctypes.c_float),
        ("airDensity",ctypes.c_float),("airTemp",ctypes.c_float),
        ("roadTemp",ctypes.c_float),("localAngularVelocity",Vec3),
        ("finalFF",ctypes.c_float),("performanceMeter",ctypes.c_float),
        ("engineBrake",ctypes.c_int),("ersRecoveryLevel",ctypes.c_int),
        ("ersPowerLevel",ctypes.c_int),("ersHeatCharging",ctypes.c_int),
        ("ersIsCharging",ctypes.c_int),("kersCurrentKJ",ctypes.c_float),
        ("drsAvailable",ctypes.c_int),("drsEnabled",ctypes.c_int),
        ("brakeTemp",ctypes.c_float*4),("clutch",ctypes.c_float),
        ("tyreTempI",ctypes.c_float*4),("tyreTempM",ctypes.c_float*4),
        ("tyreTempO",ctypes.c_float*4),("isAIControlled",ctypes.c_int),
        ("tyreContactPoint",Vec3*4),("tyreContactNormal",Vec3*4),
        ("tyreContactHeading",Vec3*4),("brakeBias",ctypes.c_float),
        ("localVelocity",Vec3),
    ]

class ACGraphics(ctypes.Structure):
    _fields_ = [
        ("packetId",ctypes.c_int),("status",ctypes.c_int),("session",ctypes.c_int),
        ("currentTime",ctypes.c_wchar*15),("lastTime",ctypes.c_wchar*15),
        ("bestTime",ctypes.c_wchar*15),("split",ctypes.c_wchar*15),
        ("completedLaps",ctypes.c_int),("position",ctypes.c_int),
        ("iCurrentTime",ctypes.c_int),("iLastTime",ctypes.c_int),
        ("iBestTime",ctypes.c_int),("sessionTimeLeft",ctypes.c_float),
        ("distanceTraveled",ctypes.c_float),("isInPit",ctypes.c_int),
        ("currentSectorIndex",ctypes.c_int),("lastSectorTime",ctypes.c_int),
        ("numberOfLaps",ctypes.c_int),("tyreCompound",ctypes.c_wchar*33),
        ("replayTimeMultiplier",ctypes.c_float),
        ("normalizedCarPosition",ctypes.c_float),("carCoordinates",Vec3),
        ("penaltyTime",ctypes.c_float),("flag",ctypes.c_int),
        ("idealLineOn",ctypes.c_int),("isInPitLane",ctypes.c_int),
        ("surfaceGrip",ctypes.c_float),("mandatoryPitDone",ctypes.c_int),
        ("windSpeed",ctypes.c_float),("windDirection",ctypes.c_float),
    ]

class ACStatic(ctypes.Structure):
    _fields_ = [
        ("smVersion",ctypes.c_wchar*15),("acVersion",ctypes.c_wchar*15),
        ("numberOfSessions",ctypes.c_int),("numCars",ctypes.c_int),
        ("carModel",ctypes.c_wchar*33),("track",ctypes.c_wchar*33),
        ("playerName",ctypes.c_wchar*33),("playerSurname",ctypes.c_wchar*33),
        ("playerNick",ctypes.c_wchar*33),("sectorCount",ctypes.c_int),
        ("maxTorque",ctypes.c_float),("maxPower",ctypes.c_float),
        ("maxRpm",ctypes.c_int),("maxFuel",ctypes.c_float),
        ("suspensionMaxTravel",ctypes.c_float*4),("tyreRadius",ctypes.c_float*4),
        ("maxTurboBoost",ctypes.c_float),("deprecated1",ctypes.c_float),
        ("deprecated2",ctypes.c_float),("penaltiesEnabled",ctypes.c_int),
        ("aidFuelRate",ctypes.c_float),("aidTireRate",ctypes.c_float),
        ("aidMechanicalDamage",ctypes.c_float),("aidAllowTyreBlankets",ctypes.c_int),
        ("aidStability",ctypes.c_float),("aidAutoClutch",ctypes.c_int),
        ("aidAutoBlip",ctypes.c_int),("hasDRS",ctypes.c_int),
        ("hasERS",ctypes.c_int),("hasKERS",ctypes.c_int),
        ("kersMaxJ",ctypes.c_float),("engineBrakeSettingsCount",ctypes.c_int),
        ("ersPowerControllerCount",ctypes.c_int),("trackSplineLength",ctypes.c_float),
        ("trackConfiguration",ctypes.c_wchar*33),("ersMaxJ",ctypes.c_float),
        ("isTimedRace",ctypes.c_int),("hasExtraLap",ctypes.c_int),
        ("tyreCompoundsName",ctypes.c_wchar*33),("nightSession",ctypes.c_int),
        ("isOnline",ctypes.c_int),("dryTyresName",ctypes.c_wchar*33),
        ("wetTyresName",ctypes.c_wchar*33),
    ]

STATUS = {0:"OFF",1:"REPLAY",2:"LIVE",3:"PAUSE"}
GEAR   = {-1:"R",0:"N",1:"1",2:"2",3:"3",4:"4",5:"5",6:"6",7:"7"}

def read_shm():
    try:
        pm = mmap.mmap(-1,ctypes.sizeof(ACPhysics),  tagname="acpmf_physics",  access=mmap.ACCESS_READ)
        gm = mmap.mmap(-1,ctypes.sizeof(ACGraphics), tagname="acpmf_graphics", access=mmap.ACCESS_READ)
        sm = mmap.mmap(-1,ctypes.sizeof(ACStatic),   tagname="acpmf_static",   access=mmap.ACCESS_READ)
        def rd(mm,cls):
            mm.seek(0); return cls.from_buffer_copy(mm.read(ctypes.sizeof(cls)))
        p=rd(pm,ACPhysics); g=rd(gm,ACGraphics); s=rd(sm,ACStatic)
        pm.close(); gm.close(); sm.close()
        return {
            "status":      STATUS.get(g.status,"OFF"),
            "car":         s.carModel,
            "track":       s.track,
            "player":      f"{s.playerName} {s.playerSurname}".strip(),
            "is_online":   bool(s.isOnline),
            "lap":         g.completedLaps,
            "lap_ms":      g.iCurrentTime,
            "last_lap_ms": g.iLastTime,
            "best_lap_ms": g.iBestTime,
            "sector":      g.currentSectorIndex,
            "norm_pos":    round(g.normalizedCarPosition,5),
            "is_in_pit":   bool(g.isInPit),
            "speed":       round(p.speedKmh,1),
            "gear":        GEAR.get(p.gear,str(p.gear)),
            "gear_int":    p.gear,
            "rpms":        p.rpms,
            "max_rpm":     s.maxRpm,
            "throttle":    round(p.gas,3),
            "brake":       round(p.brake,3),
            "clutch":      round(p.clutch,3),
            "steer":       round(p.steerAngle,2),
            "fuel":        round(p.fuel,1),
            "turbo":       round(p.turboBoost,3),
            "drs":         bool(p.drsEnabled),
            "tc":          round(p.tc,3),
            "abs":         round(p.abs,3),
            "g_lat":       round(p.accG.x,3),
            "g_lon":       round(p.accG.z,3),
            "pos_x":       round(g.carCoordinates.x,2),
            "pos_y":       round(g.carCoordinates.y,2),
            "pos_z":       round(g.carCoordinates.z,2),
            "air_temp":    round(p.airTemp,1),
            "road_temp":   round(p.roadTemp,1),
            "grip":        round(g.surfaceGrip,3),
            "tyres":[{
                "label":lb,
                "temp_i":round(p.tyreTempI[i],1),
                "temp_m":round(p.tyreTempM[i],1),
                "temp_o":round(p.tyreTempO[i],1),
                "pressure":round(p.wheelsPressure[i],2),
                "wear":round(p.tyreWear[i],3),
                "slip":round(p.wheelSlip[i],3),
                "brake_t":round(p.brakeTemp[i],1),
            } for i,lb in enumerate(["FL","FR","RL","RR"])],
        }
    except Exception as e:
        return {"status":"OFF","error":str(e)}

@app.websocket("/ws")
async def ws_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_text(json.dumps(read_shm()))
            await asyncio.sleep(0.05)
    except (WebSocketDisconnect, Exception):
        pass

@app.get("/data")
def get_data(): return read_shm()

@app.get("/health")
def health(): return {"ok":True}

if __name__ == "__main__":
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=False)
''',

# ── Vue files ─────────────────────────────────────────────────────────────────
"frontend/src/App.vue": '''<template>
  <div id="app"><Dashboard /></div>
</template>
<script setup>
import Dashboard from \'./components/Dashboard.vue\'
</script>
<style>
*,*::before,*::after{box-sizing:border-box;margin:0;padding:0}
:root{
  --bg:#0a0a0a;--bg2:#111;--bg3:#1a1a1a;--border:#2a2a2a;
  --red:#e03030;--green:#3daa10;--amber:#d4900f;--purple:#7f77dd;
  --text:#e8e8e8;--muted:#555;--mono:\'Courier New\',monospace;
}
body{background:var(--bg);color:var(--text);font-family:var(--mono);overflow-x:hidden}
#app{min-height:100vh;padding:10px}
</style>
''',

"frontend/src/components/GpsMap.vue": '''<template>
  <div class="gps-wrap">
    <div class="gps-header">
      <span class="hl">tracé gps · {{ trackName }}</span>
      <span class="hl">{{ pointCount }} pts · tour {{ lap }}</span>
    </div>
    <canvas ref="canvas" :width="SIZE" :height="SIZE" class="gps-canvas"></canvas>
  </div>
</template>
<script setup>
import { ref, watch, onMounted, onUnmounted } from \'vue\'
const props = defineProps({
  posX:{type:Number,default:0}, posZ:{type:Number,default:0},
  speed:{type:Number,default:0}, lap:{type:Number,default:0},
  trackName:{type:String,default:\'---\'}, status:{type:String,default:\'OFF\'},
})
const SIZE=300, MARGIN=20
const canvas=ref(null), pointCount=ref(0)
const trackPoints=ref([]), lapPoints=ref([])
let lastLap=-1, minX=Infinity, maxX=-Infinity, minZ=Infinity, maxZ=-Infinity, animFrame=null

function speedToColor(spd){
  const t=Math.min(1,spd/280)
  if(t<0.25) return `rgb(30,${Math.round(80+t*4*120)},${Math.round(255-t*4*55)})`
  if(t<0.5){const u=(t-0.25)*4;return `rgb(${Math.round(30+u*170)},${Math.round(200-u*60)},0)`}
  if(t<0.75){const u=(t-0.5)*4;return `rgb(${Math.round(200+u*55)},${Math.round(140-u*100)},0)`}
  return `rgb(255,${Math.round(40-(t-0.75)*4*40)},0)`
}
function norm(v,mn,mx){return mx===mn?0.5:(v-mn)/(mx-mn)}
function toCanvas(x,z){
  return [MARGIN+norm(x,minX,maxX)*(SIZE-MARGIN*2), MARGIN+norm(z,minZ,maxZ)*(SIZE-MARGIN*2)]
}
function draw(){
  const ctx=canvas.value?.getContext(\'2d\'); if(!ctx) return
  ctx.clearRect(0,0,SIZE,SIZE)
  ctx.fillStyle=\'#0a0a0a\'; ctx.fillRect(0,0,SIZE,SIZE)
  if(trackPoints.value.length<2){
    ctx.fillStyle=\'#333\'; ctx.font=\'11px Courier New\'; ctx.textAlign=\'center\'
    ctx.fillText(\'En attente GPS...\',SIZE/2,SIZE/2); return
  }
  // Tracé circuit fond
  ctx.lineWidth=7; ctx.strokeStyle=\'#1e1e1e\'; ctx.lineCap=\'round\'; ctx.lineJoin=\'round\'
  ctx.beginPath()
  trackPoints.value.forEach((p,i)=>{const[cx,cz]=toCanvas(p.x,p.z);i===0?ctx.moveTo(cx,cz):ctx.lineTo(cx,cz)})
  ctx.stroke()
  // Contour blanc
  ctx.lineWidth=1.5; ctx.strokeStyle=\'rgba(255,255,255,0.12)\'
  ctx.beginPath()
  trackPoints.value.forEach((p,i)=>{const[cx,cz]=toCanvas(p.x,p.z);i===0?ctx.moveTo(cx,cz):ctx.lineTo(cx,cz)})
  ctx.stroke()
  // Tour colorié
  if(lapPoints.value.length>1){
    for(let i=1;i<lapPoints.value.length;i++){
      const p0=lapPoints.value[i-1],p1=lapPoints.value[i]
      const[x0,z0]=toCanvas(p0.x,p0.z),[x1,z1]=toCanvas(p1.x,p1.z)
      ctx.lineWidth=3; ctx.strokeStyle=speedToColor(p1.spd)
      ctx.beginPath(); ctx.moveTo(x0,z0); ctx.lineTo(x1,z1); ctx.stroke()
    }
  }
  // Position actuelle
  if(lapPoints.value.length>0){
    const last=lapPoints.value[lapPoints.value.length-1]
    const[cx,cz]=toCanvas(last.x,last.z)
    ctx.beginPath(); ctx.arc(cx,cz,8,0,Math.PI*2); ctx.fillStyle=\'rgba(224,48,48,0.2)\'; ctx.fill()
    ctx.beginPath(); ctx.arc(cx,cz,4,0,Math.PI*2); ctx.fillStyle=\'#e03030\'; ctx.fill()
    ctx.beginPath(); ctx.arc(cx,cz,4,0,Math.PI*2); ctx.strokeStyle=\'white\'; ctx.lineWidth=1; ctx.stroke()
  }
  // Légende
  const gx=MARGIN,gy=SIZE-MARGIN-6,gw=SIZE-MARGIN*2
  const grad=ctx.createLinearGradient(gx,0,gx+gw,0)
  grad.addColorStop(0,\'rgb(30,80,255)\'); grad.addColorStop(0.33,\'rgb(30,200,0)\')
  grad.addColorStop(0.66,\'rgb(255,140,0)\'); grad.addColorStop(1,\'rgb(255,0,0)\')
  ctx.fillStyle=grad; ctx.fillRect(gx,gy,gw,4)
  ctx.fillStyle=\'#444\'; ctx.font=\'9px Courier New\'
  ctx.textAlign=\'left\';   ctx.fillText(\'0\',gx,gy+14)
  ctx.textAlign=\'center\'; ctx.fillText(\'140\',gx+gw/2,gy+14)
  ctx.textAlign=\'right\';  ctx.fillText(\'280+\',gx+gw,gy+14)
}
watch(()=>[props.posX,props.posZ,props.speed,props.lap,props.status],()=>{
  if(props.status!==\'LIVE\') return
  const x=props.posX, z=props.posZ
  if(props.lap!==lastLap){lastLap=props.lap;lapPoints.value=[]}
  if(x<minX)minX=x; if(x>maxX)maxX=x; if(z<minZ)minZ=z; if(z>maxZ)maxZ=z
  const last=trackPoints.value[trackPoints.value.length-1]
  const dist=last?Math.sqrt((x-last.x)**2+(z-last.z)**2):999
  if(dist>2){trackPoints.value.push({x,z});if(trackPoints.value.length>5000)trackPoints.value.shift()}
  const lastL=lapPoints.value[lapPoints.value.length-1]
  const distL=lastL?Math.sqrt((x-lastL.x)**2+(z-lastL.z)**2):999
  if(distL>1) lapPoints.value.push({x,z,spd:props.speed})
  pointCount.value=trackPoints.value.length
  if(animFrame) cancelAnimationFrame(animFrame)
  animFrame=requestAnimationFrame(draw)
})
onMounted(()=>draw())
onUnmounted(()=>{if(animFrame)cancelAnimationFrame(animFrame)})
</script>
<style scoped>
.gps-wrap{display:flex;flex-direction:column;gap:6px;background:#111;border:0.5px solid #2a2a2a;border-radius:8px;padding:10px}
.gps-header{display:flex;justify-content:space-between}
.hl{font-size:10px;color:#555;font-family:\'Courier New\',monospace}
.gps-canvas{border-radius:6px;display:block;width:100%;height:auto}
</style>
''',

"frontend/src/components/RpmGauge.vue": '''<template>
  <div style="display:flex;justify-content:center">
    <svg viewBox="0 0 160 130" width="155">
      <path :d="arcPath(0,1)" fill="none" stroke="#1e1e1e" stroke-width="10" stroke-linecap="round"/>
      <path :d="arcPath(0.85,1)" fill="none" stroke="rgba(224,48,48,0.2)" stroke-width="10"/>
      <path :d="arcPath(0,rpmPct)" fill="none" stroke="#e03030" stroke-width="10" stroke-linecap="round"/>
      <circle cx="80" cy="86" r="52" fill="none" stroke="#1a1a1a" stroke-width="0.5"/>
      <text x="80" y="82" text-anchor="middle" font-size="18" font-weight="500" fill="#e8e8e8" font-family="Courier New">{{ rpm.toLocaleString() }}</text>
      <text x="80" y="96" text-anchor="middle" font-size="10" fill="#555" font-family="Courier New">rpm</text>
      <rect x="63" y="104" width="34" height="18" rx="4" fill="rgba(224,48,48,0.1)" stroke="#2a2a2a" stroke-width="0.5"/>
      <text x="80" y="117" text-anchor="middle" font-size="11" font-weight="500" fill="#e03030" font-family="Courier New">{{ gear }}</text>
      <text x="18" y="126" font-size="8" fill="#444" font-family="Courier New">0</text>
      <text x="142" y="126" text-anchor="end" font-size="8" fill="#444" font-family="Courier New">{{ Math.round(maxRpm/1000) }}k</text>
    </svg>
  </div>
</template>
<script setup>
import { computed } from \'vue\'
const props = defineProps({ rpm:{type:Number,default:0}, maxRpm:{type:Number,default:9000}, gear:{type:String,default:\'N\'} })
const rpmPct = computed(()=>Math.min(1,props.rpm/props.maxRpm))
function polarToXY(cx,cy,r,a){ const rad=(a-90)*Math.PI/180; return [cx+r*Math.cos(rad),cy+r*Math.sin(rad)] }
function arcPath(s,e){
  const cx=80,cy=86,r=62
  const[x1,y1]=polarToXY(cx,cy,r,210+s*300)
  const[x2,y2]=polarToXY(cx,cy,r,210+e*300)
  return `M ${x1} ${y1} A ${r} ${r} 0 ${(e-s)*300>180?1:0} 1 ${x2} ${y2}`
}
</script>
''',

"frontend/src/components/TyreWidget.vue": '''<template>
  <div class="tyre" :style="{borderColor:borderColor}">
    <div class="tl">{{ tyre.label }}</div>
    <div class="temp" :style="{color:tempColor}">{{ tyre.temp_m }}°</div>
    <div class="row"><span class="lbl">in</span><span>{{ tyre.temp_i }}°</span></div>
    <div class="row"><span class="lbl">out</span><span>{{ tyre.temp_o }}°</span></div>
    <div class="row"><span class="lbl">bar</span><span>{{ tyre.pressure }}</span></div>
    <div class="row"><span class="lbl">frein</span><span>{{ tyre.brake_t }}°</span></div>
    <div class="wear-bar"><div class="wear-fill" :style="{width:(tyre.wear*100)+\'%\',background:wearColor}"></div></div>
  </div>
</template>
<script setup>
import { computed } from \'vue\'
const props = defineProps({ tyre:Object })
const tempColor  = computed(()=>{ const t=props.tyre.temp_m??0; return t>100?\'#e03030\':t>85?\'#d4900f\':\'#3daa10\' })
const borderColor= computed(()=>{ const t=props.tyre.temp_m??0; return t>100?\'#e03030\':t>85?\'#d4900f\':\'#3daa10\' })
const wearColor  = computed(()=>{ const w=props.tyre.wear??0;   return w>0.7?\'#e03030\':w>0.4?\'#d4900f\':\'#3daa10\' })
</script>
<style scoped>
.tyre{border:0.5px solid #3daa10;border-radius:6px;padding:7px 8px;background:#0f0f0f;display:flex;flex-direction:column;gap:3px;transition:border-color 0.3s}
.tl{font-size:10px;color:#555}.temp{font-size:22px;font-weight:500;line-height:1.1}
.row{display:flex;justify-content:space-between;font-size:11px;color:#888}.lbl{color:#444}
.wear-bar{height:3px;background:#1e1e1e;border-radius:2px;margin-top:3px;overflow:hidden}
.wear-fill{height:100%;border-radius:2px;transition:width 0.2s}
</style>
''',

"frontend/src/components/Dashboard.vue": '''<template>
  <div class="dash">
    <div class="header">
      <div class="hi"><span class="hl">driver</span><span class="hv">{{ d.player||\'---\' }}</span></div>
      <div class="hi"><span class="hl">car</span><span class="hv">{{ d.car||\'---\' }}</span></div>
      <div class="hi"><span class="hl">circuit</span><span class="hv">{{ d.track||\'---\' }}</span></div>
      <div class="hi"><span class="hl">mode</span><span class="hv">{{ d.is_online?\'ONLINE\':\'OFFLINE\' }}</span></div>
      <div class="hi live"><span class="hl">tour actuel</span><span class="hv big">{{ msToStr(d.lap_ms) }}</span></div>
      <div class="hi"><span class="hl">delta</span><span class="hv" :class="delta>=0?\'red\':\'green\'">{{ delta>=0?\'+\':\'\'}}{{ (delta/1000).toFixed(3) }}s</span></div>
      <div class="hi"><span class="hl">best</span><span class="hv purple">{{ msToStr(d.best_lap_ms) }}</span></div>
      <div class="hi"><span class="hl">lap</span><span class="hv">{{ d.lap??\'--\' }}</span></div>
      <div class="hi" :class="wsOk?\'ok\':\'err\'"><span class="hl">ws</span><span class="hv">{{ wsOk?\'LIVE\':\'OFF\' }}</span></div>
    </div>

    <div class="main">
      <!-- Gauche : RPM + GPS -->
      <div class="left-col">
        <div class="panel">
          <RpmGauge :rpm="d.rpms??0" :max-rpm="d.max_rpm??9000" :gear="d.gear??\'N\'"/>
          <div class="bars">
            <div class="bar-row"><span class="hl">fuel</span><div class="track"><div class="fill amber" :style="{width:fuelPct+\'%\'}"></div></div><span class="bv">{{ d.fuel??0 }}L</span></div>
            <div class="bar-row"><span class="hl">turbo</span><div class="track"><div class="fill purple" :style="{width:turboPct+\'%\'}"></div></div><span class="bv">{{ d.turbo??0 }}</span></div>
          </div>
        </div>
        <GpsMap :pos-x="d.pos_x??0" :pos-z="d.pos_z??0" :speed="d.speed??0" :lap="d.lap??0" :track-name="d.track??\'---\'" :status="d.status??\'OFF\'"/>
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
          <div class="gear" :class="d.brake>0.05?\'brk\':d.throttle>0.05?\'thr\':\'\'">{{ d.gear??\'N\' }}</div>
          <div class="mini">
            <div><span class="hl">G-lat</span><span class="sv amber">{{ d.g_lat?.toFixed(2)??\'0.00\' }}g</span></div>
            <div><span class="hl">G-lon</span><span class="sv red">{{ d.g_lon?.toFixed(2)??\'0.00\' }}g</span></div>
            <div><span class="hl">air</span><span class="sv">{{ d.air_temp??\'--\' }}°</span></div>
            <div><span class="hl">piste</span><span class="sv">{{ d.road_temp??\'--\' }}°</span></div>
            <div><span class="hl">grip</span><span class="sv">{{ d.grip??\'--\' }}</span></div>
            <div><span class="hl">DRS</span><span class="sv" :class="d.drs?\'green\':\'muted\'">{{ d.drs?\'ON\':\'OFF\' }}</span></div>
          </div>
        </div>
        <div class="inputs">
          <div class="ir"><span class="hl w50">throttle</span><div class="track"><div class="fill green" :style="{width:((d.throttle??0)*100)+\'%\'}"></div></div><span class="bv">{{ Math.round((d.throttle??0)*100) }}%</span></div>
          <div class="ir"><span class="hl w50">brake</span><div class="track"><div class="fill red" :style="{width:((d.brake??0)*100)+\'%\'}"></div></div><span class="bv">{{ Math.round((d.brake??0)*100) }}%</span></div>
          <div class="ir"><span class="hl w50">steering</span><div class="track st"><div class="sc"></div><div class="fill amber sf" :style="steerStyle"></div></div><span class="bv">{{ d.steer?.toFixed(1)??\'0.0\' }}°</span></div>
        </div>
        <div class="sectors">
          <div class="sec" v-for="(s,i) in [{c:\'#e03030\'},{c:\'#d4900f\'},{c:\'#3daa10\'}]" :key="i" :style="{borderLeftColor:s.c}">
            <div class="hl">S{{ i+1 }}</div>
            <div class="sv">{{ msToStr(i===(d.sector??0)?d.lap_ms:(i<(d.sector??0)?d.last_lap_ms:0)) }}</div>
          </div>
          <div class="sec total"><div class="hl">total</div><div class="sv purple">{{ msToStr(d.lap_ms) }}</div></div>
        </div>
      </div>

      <!-- Droite : pneus -->
      <div class="panel">
        <div class="hl" style="margin-bottom:8px">températures pneus</div>
        <div class="tyre-grid">
          <TyreWidget v-for="t in (d.tyres??defaultTyres)" :key="t.label" :tyre="t"/>
        </div>
        <div style="margin-top:10px;border-top:0.5px solid #2a2a2a;padding-top:8px">
          <div class="hl">compound</div><div class="sv">{{ d.tyre_compound||\'---\' }}</div>
        </div>
      </div>
    </div>

    <div class="panel chart-panel">
      <div class="hl" style="margin-bottom:6px">vitesse · historique temps réel</div>
      <canvas ref="chartCanvas" height="70"></canvas>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from \'vue\'
import { Chart, LineElement, PointElement, LinearScale, CategoryScale, Filler, LineController } from \'chart.js\'
import RpmGauge   from \'./RpmGauge.vue\'
import TyreWidget from \'./TyreWidget.vue\'
import GpsMap     from \'./GpsMap.vue\'

Chart.register(LineElement, PointElement, LinearScale, CategoryScale, Filler, LineController)

const d=ref({}), wsOk=ref(false), chartCanvas=ref(null)
let chart=null, ws=null
const MAX_PTS=120

const delta     = computed(()=>(d.value.lap_ms??0)-(d.value.best_lap_ms??0))
const fuelPct   = computed(()=>Math.min(100,((d.value.fuel??0)/80)*100))
const turboPct  = computed(()=>Math.min(100,((d.value.turbo??0)/3)*100))
const steerStyle = computed(()=>{
  const v=d.value.steer??0, pct=Math.min(Math.abs(v)/180*50,50)
  return v>=0?{left:\'50%\',width:pct+\'%\'}:{left:(50-pct)+\'%\',width:pct+\'%\'}
})

const defaultTyres=[
  {label:\'FL\',temp_i:0,temp_m:0,temp_o:0,pressure:0,wear:0,brake_t:0},
  {label:\'FR\',temp_i:0,temp_m:0,temp_o:0,pressure:0,wear:0,brake_t:0},
  {label:\'RL\',temp_i:0,temp_m:0,temp_o:0,pressure:0,wear:0,brake_t:0},
  {label:\'RR\',temp_i:0,temp_m:0,temp_o:0,pressure:0,wear:0,brake_t:0},
]

function msToStr(ms){
  if(!ms||ms<=0) return \'--:--.---\'
  const s=Math.floor(ms/1000),m=Math.floor(s/60)
  return `${m}:${String(s%60).padStart(2,\'0\')}.${String(ms%1000).padStart(3,\'0\')}`
}

function initChart(){
  chart=new Chart(chartCanvas.value,{
    type:\'line\',
    data:{
      labels:Array(MAX_PTS).fill(\'\'),
      datasets:[{data:Array(MAX_PTS).fill(null),borderColor:\'#e03030\',borderWidth:1.5,fill:true,backgroundColor:\'rgba(224,48,48,0.08)\',pointRadius:0,tension:0.3}]
    },
    options:{
      animation:false,responsive:true,maintainAspectRatio:false,
      plugins:{legend:{display:false}},
      scales:{
        x:{display:false},
        y:{min:0,max:350,grid:{color:\'rgba(255,255,255,0.04)\'},ticks:{color:\'#555\',font:{family:\'Courier New\',size:10},maxTicksLimit:5}}
      }
    }
  })
}

function updateChart(speed){
  if(!chart) return
  const data=chart.data.datasets[0].data
  data.push(speed); if(data.length>MAX_PTS) data.shift()
  chart.update(\'none\')
}

function connect(){
  const wsHost=window.location.hostname
  ws=new WebSocket(`ws://${wsHost}:8000/ws`)
  ws.onopen  =()=>{ wsOk.value=true }
  ws.onclose =()=>{ wsOk.value=false; setTimeout(connect,2000) }
  ws.onerror =()=>{ wsOk.value=false }
  ws.onmessage=(e)=>{
    const p=JSON.parse(e.data); d.value=p
    if(p.status===\'LIVE\') updateChart(p.speed??0)
  }
}

onMounted(()=>{ initChart(); connect() })
onUnmounted(()=>{ ws?.close(); chart?.destroy() })
</script>

<style scoped>
.dash{display:flex;flex-direction:column;gap:8px}
.header{display:flex;align-items:stretch;background:#111;border:0.5px solid #2a2a2a;border-radius:8px;overflow:hidden}
.hi{padding:6px 12px;border-right:0.5px solid #2a2a2a;display:flex;flex-direction:column;gap:1px}
.hi:last-child{border-right:none}
.hi.live{border-left:2px solid #e03030}
.hi.ok .hv{color:#3daa10}.hi.err .hv{color:#e03030}
.hl{font-size:10px;color:#555}.hv{font-size:13px;font-weight:500}.hv.big{font-size:17px}
.red{color:#e03030}.green{color:#3daa10}.amber{color:#d4900f}.purple{color:#7f77dd}.muted{color:#555}
.main{display:grid;grid-template-columns:310px 1fr 170px;gap:8px;align-items:start}
.left-col{display:flex;flex-direction:column;gap:8px}
.panel{background:#111;border:0.5px solid #2a2a2a;border-radius:8px;padding:10px 12px}
.bars{width:100%;display:flex;flex-direction:column;gap:6px;margin-top:6px}
.bar-row,.ir{display:flex;align-items:center;gap:6px}
.w50{min-width:50px}
.track{flex:1;height:4px;background:#1e1e1e;border-radius:2px;overflow:hidden;position:relative}
.fill{height:100%;border-radius:2px;transition:width 0.05s}
.fill.green{background:#3daa10}.fill.red{background:#e03030}.fill.amber{background:#d4900f}.fill.purple{background:#7f77dd}
.bv{font-size:10px;color:#555;min-width:36px;text-align:right}
.center{display:flex;flex-direction:column;gap:10px}
.speed-row{display:flex;align-items:flex-end;gap:12px}
.speed{font-size:72px;line-height:1;font-weight:500;letter-spacing:-3px}
.sline{width:72px;height:2px;background:#e03030;margin:4px 0}
.gear{font-size:60px;line-height:1;font-weight:500;color:#e03030;padding:4px 16px;border:0.5px solid #2a2a2a;border-radius:8px;transition:background 0.1s}
.gear.brk{background:rgba(224,48,48,0.15)}.gear.thr{background:rgba(61,170,16,0.12)}
.mini{display:grid;grid-template-columns:1fr 1fr;gap:4px 14px;flex:1}
.mini div{display:flex;flex-direction:column}.sv{font-size:13px;font-weight:500}
.inputs{display:flex;flex-direction:column;gap:5px;padding-top:8px;border-top:0.5px solid #2a2a2a}
.st{position:relative}.sc{position:absolute;left:50%;top:0;width:0.5px;height:100%;background:#333}
.sf{position:absolute;top:0;height:100%;background:#d4900f;border-radius:2px}
.sectors{display:grid;grid-template-columns:repeat(4,1fr);gap:6px;padding-top:8px;border-top:0.5px solid #2a2a2a}
.sec{border-left:2px solid #2a2a2a;padding:5px 8px;background:#0f0f0f;border-radius:0 6px 6px 0}
.sec.total{border-left-color:#7f77dd}
.tyre-grid{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.chart-panel{}
</style>
''',

# ── Docker ────────────────────────────────────────────────────────────────────
"frontend/Dockerfile": '''FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
''',

"frontend/nginx.conf": '''server {
    listen 80;
    root /usr/share/nginx/html;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /ws {
        proxy_pass http://host.docker.internal:8000/ws;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_read_timeout 86400;
    }

    location /data {
        proxy_pass http://host.docker.internal:8000/data;
        proxy_set_header Host $host;
    }

    location /health {
        proxy_pass http://host.docker.internal:8000/health;
    }
}
''',

"docker-compose.yml": '''version: "3.8"
services:
  frontend:
    build: ./frontend
    ports:
      - "80:80"
    extra_hosts:
      - "host.docker.internal:host-gateway"
    restart: unless-stopped
''',

"frontend/vite.config.js": '''import { defineConfig } from \'vite\'
import vue from \'@vitejs/plugin-vue\'
export default defineConfig({
  plugins: [vue()],
  server: {
    host: \'0.0.0.0\',
    port: 5173,
    proxy: {
      \'/ws\':     { target: \'ws://localhost:8000\',   ws: true, changeOrigin: true },
      \'/data\':   { target: \'http://localhost:8000\', changeOrigin: true },
      \'/health\': { target: \'http://localhost:8000\', changeOrigin: true },
    }
  }
})
''',

"requirements.txt": "fastapi\nuvicorn[standard]\ninfluxdb-client==1.50.0\npython-dotenv==1.0.1\nwebsockets\n",
}

for path, content in files.items():
    dirpath = os.path.dirname(path)
    if dirpath:
        os.makedirs(dirpath, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  ✓  {path}")

print("""
Tout est prêt.

── Dev local ────────────────────────────────────────────────────
  Terminal 1 :  python server.py
  Terminal 2 :  cd frontend && npm run dev
  → http://localhost:5173

── Production Docker (réseau complet) ───────────────────────────
  Terminal 1 :  python server.py          (doit rester sur Windows)
  Terminal 2 :  docker-compose up --build
  → http://192.168.1.13:80  depuis n\'importe quel appareil
""")