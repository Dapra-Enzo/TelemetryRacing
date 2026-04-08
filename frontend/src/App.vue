<template>
  <div id="app">
    <NavMenu />
    <div class="page-content">
      <router-view />
    </div>
  </div>
</template>
<script setup>
import NavMenu from './components/NavMenu.vue'
</script>
<style>
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0 }
:root {
  --bg:     #0a0a0a;
  --bg2:    #111;
  --bg3:    #1a1a1a;
  --border: #2a2a2a;
  --red:    #e03030;
  --green:  #3daa10;
  --amber:  #d4900f;
  --purple: #7f77dd;
  --cyan:   #00b4cc;
  --text:   #e8e8e8;
  --muted:  #555;
  --mono:   'Courier New', monospace;
  --nav-h:  42px;
}
body {
  background: var(--bg);
  color: var(--text);
  font-family: var(--mono);
  overflow-x: hidden;
}
#app { min-height: 100vh; }
.page-content { padding: 10px; padding-top: calc(var(--nav-h) + 10px); }
</style>
