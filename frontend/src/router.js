import { createRouter, createWebHashHistory } from 'vue-router'
import ListPage from './views/ListPage.vue'
import DetailPage from './views/DetailPage.vue'

export const router = createRouter({
  history: createWebHashHistory(),
  routes: [
    { path: '/', name: 'list', component: ListPage },
    { path: '/item/:id', name: 'detail', component: DetailPage },
  ],
  scrollBehavior() {
    return { top: 0 }
  },
})
