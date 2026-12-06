<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { apiRequest } from '../api'

const route = useRoute()
const router = useRouter()

const games = ref([])
const total = ref(0)
const totalPages = ref(1)
const loading = ref(false)
const error = ref('')

const search = ref(route.query.search || '')
const category = ref(route.query.category || '')
const players = ref(route.query.players || '')
const page = ref(Number(route.query.page) || 1)

const categories = ['strategy', 'family', 'party', 'cooperative', 'card']

async function fetchGames() {
  loading.value = true
  error.value = ''
  try {
    const params = new URLSearchParams()
    if (search.value) params.set('search', search.value)
    if (category.value) params.set('category', category.value)
    if (players.value) params.set('players', players.value)
    params.set('page', String(page.value))
    params.set('page_size', '6')

    const data = await apiRequest(`/api/games?${params.toString()}`)
    games.value = data.items
    total.value = data.total
    totalPages.value = data.total_pages
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function updateUrl(newPage = 1) {
  const query = {}
  if (search.value) query.search = search.value
  if (category.value) query.category = category.value
  if (players.value) query.players = players.value
  if (newPage > 1) query.page = String(newPage)
  router.push({ query })
}

watch(
  () => route.query,
  (q) => {
    search.value = q.search || ''
    category.value = q.category || ''
    players.value = q.players || ''
    page.value = Number(q.page) || 1
    fetchGames()
  },
  { immediate: true }
)
</script>

<template>
  <div>
    <h1>Catalog</h1>

    <!-- Filters -->
    <form @submit.prevent="updateUrl(1)">
      <div>
        <label>Search</label>
        <input v-model="search" type="text" placeholder="Game title..." />
      </div>

      <div>
        <label>Category</label>
        <select v-model="category" @change="updateUrl(1)">
          <option value="">All</option>
          <option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
        </select>
      </div>

      <div>
        <label>Players</label>
        <input v-model="players" type="number" min="1" max="20" placeholder="Any" />
      </div>

      <button type="submit">Filter</button>
    </form>

    <p v-if="error">{{ error }}</p>
    <p v-else-if="loading">Loading games...</p>

    <!-- Game List -->
    <ul v-else>
      <li v-for="game in games" :key="game.id">
        <RouterLink :to="`/games/${game.id}`">
          <h2>{{ game.title }} ({{ game.category }})</h2>
          <p>{{ game.min_players }}-{{ game.max_players }} players | {{ game.playtime_minutes }} min</p>
          <p>{{ game.copies_available }} / {{ game.copies_owned }} available</p>
        </RouterLink>
      </li>
    </ul>

    <!-- Pagination -->
    <div>
      <span>{{ total }} games total</span>
      <button :disabled="page <= 1" @click="updateUrl(page - 1)">Prev</button>
      <span>Page {{ page }} / {{ totalPages }}</span>
      <button :disabled="page >= totalPages" @click="updateUrl(page + 1)">Next</button>
    </div>
  </div>
</template>
