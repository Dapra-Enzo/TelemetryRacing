import { createRouter, createWebHistory } from 'vue-router'
import Dashboard     from '../components/Dashboard.vue'
import TelemetryPage from '../pages/TelemetryPage.vue'
import GlobalView    from '../pages/GlobalView.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/',           component: Dashboard,     name: 'dashboard' },
    { path: '/telemetry',  component: TelemetryPage, name: 'telemetry' },
    { path: '/global',     component: GlobalView,    name: 'global' },
  ],
})
