import { createRouter, createWebHistory } from 'vue-router'
import CatalogView from './views/CatalogView.vue'
import GameDetailView from './views/GameDetailView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'Catalog', component: CatalogView },
    { path: '/games/:id', name: 'GameDetail', component: GameDetailView },
  ],
})

export default router
