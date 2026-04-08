<template>
  <div class="gps-wrap">
    <div class="gps-header">
      <span class="hl">tracé gps · {{ trackName }}</span>
      <span class="hl">{{ pointCount }} pts · tour {{ lap }}</span>
    </div>
    <canvas ref="canvas" :width="SIZE" :height="SIZE" class="gps-canvas"></canvas>
  </div>
</template>
<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
const props = defineProps({
  posX:{type:Number,default:0}, posZ:{type:Number,default:0},
  speed:{type:Number,default:0}, lap:{type:Number,default:0},
  trackName:{type:String,default:'---'}, status:{type:String,default:'OFF'},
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
  const ctx=canvas.value?.getContext('2d'); if(!ctx) return
  ctx.clearRect(0,0,SIZE,SIZE)
  ctx.fillStyle='#0a0a0a'; ctx.fillRect(0,0,SIZE,SIZE)
  if(trackPoints.value.length<2){
    ctx.fillStyle='#333'; ctx.font='11px Courier New'; ctx.textAlign='center'
    ctx.fillText('En attente GPS...',SIZE/2,SIZE/2); return
  }
  // Tracé circuit fond
  ctx.lineWidth=7; ctx.strokeStyle='#1e1e1e'; ctx.lineCap='round'; ctx.lineJoin='round'
  ctx.beginPath()
  trackPoints.value.forEach((p,i)=>{const[cx,cz]=toCanvas(p.x,p.z);i===0?ctx.moveTo(cx,cz):ctx.lineTo(cx,cz)})
  ctx.stroke()
  // Contour blanc
  ctx.lineWidth=1.5; ctx.strokeStyle='rgba(255,255,255,0.12)'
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
    ctx.beginPath(); ctx.arc(cx,cz,8,0,Math.PI*2); ctx.fillStyle='rgba(224,48,48,0.2)'; ctx.fill()
    ctx.beginPath(); ctx.arc(cx,cz,4,0,Math.PI*2); ctx.fillStyle='#e03030'; ctx.fill()
    ctx.beginPath(); ctx.arc(cx,cz,4,0,Math.PI*2); ctx.strokeStyle='white'; ctx.lineWidth=1; ctx.stroke()
  }
  // Légende
  const gx=MARGIN,gy=SIZE-MARGIN-6,gw=SIZE-MARGIN*2
  const grad=ctx.createLinearGradient(gx,0,gx+gw,0)
  grad.addColorStop(0,'rgb(30,80,255)'); grad.addColorStop(0.33,'rgb(30,200,0)')
  grad.addColorStop(0.66,'rgb(255,140,0)'); grad.addColorStop(1,'rgb(255,0,0)')
  ctx.fillStyle=grad; ctx.fillRect(gx,gy,gw,4)
  ctx.fillStyle='#444'; ctx.font='9px Courier New'
  ctx.textAlign='left';   ctx.fillText('0',gx,gy+14)
  ctx.textAlign='center'; ctx.fillText('140',gx+gw/2,gy+14)
  ctx.textAlign='right';  ctx.fillText('280+',gx+gw,gy+14)
}
watch(()=>[props.posX,props.posZ,props.speed,props.lap,props.status],()=>{
  if(props.status!=='LIVE') return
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
.hl{font-size:10px;color:#555;font-family:'Courier New',monospace}
.gps-canvas{border-radius:6px;display:block;width:100%;height:auto}
</style>
