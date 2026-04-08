<template>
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
import { computed } from 'vue'
const props = defineProps({ rpm:{type:Number,default:0}, maxRpm:{type:Number,default:9000}, gear:{type:String,default:'N'} })
const rpmPct = computed(()=>Math.min(1,props.rpm/props.maxRpm))
function polarToXY(cx,cy,r,a){ const rad=(a-90)*Math.PI/180; return [cx+r*Math.cos(rad),cy+r*Math.sin(rad)] }
function arcPath(s,e){
  const cx=80,cy=86,r=62
  const[x1,y1]=polarToXY(cx,cy,r,210+s*300)
  const[x2,y2]=polarToXY(cx,cy,r,210+e*300)
  return `M ${x1} ${y1} A ${r} ${r} 0 ${(e-s)*300>180?1:0} 1 ${x2} ${y2}`
}
</script>
