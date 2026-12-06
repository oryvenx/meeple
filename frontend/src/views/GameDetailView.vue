<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { apiRequest } from '../api'

const route = useRoute()
const game = ref(null)
const loadError = ref('')

const categories = ['strategy', 'family', 'party', 'cooperative', 'card']

const editForm = ref({})
const editError = ref('')
const editFieldErrors = ref({})
const editSuccess = ref('')

const borrowerName = ref('')
const dueAt = ref('')
const lendError = ref('')
const lendFieldErrors = ref({})

async function loadGame() {
  loadError.value = ''
  try {
    const data = await apiRequest(`/api/games/${route.params.id}`)
    game.value = data
    editForm.value = {
      title: data.title,
      category: data.category,
      min_players: data.min_players,
      max_players: data.max_players,
      playtime_minutes: data.playtime_minutes,
      min_age: data.min_age,
      copies_owned: data.copies_owned,
    }
  } catch (err) {
    loadError.value = err.message
  }
}

async function saveGame() {
  editError.value = ''
  editFieldErrors.value = {}
  editSuccess.value = ''
  try {
    await apiRequest(`/api/games/${route.params.id}`, {
      method: 'PATCH',
      body: JSON.stringify(editForm.value),
    })
    editSuccess.value = 'Saved!'
    await loadGame()
  } catch (err) {
    editError.value = err.message
    editFieldErrors.value = err.fieldErrors || {}
  }
}

async function lendCopy() {
  lendError.value = ''
  lendFieldErrors.value = {}
  try {
    const body = { borrower_name: borrowerName.value }
    if (dueAt.value) body.due_at = dueAt.value

    await apiRequest(`/api/games/${route.params.id}/loans`, {
      method: 'POST',
      body: JSON.stringify(body),
    })
    borrowerName.value = ''
    dueAt.value = ''
    await loadGame()
  } catch (err) {
    lendError.value = err.message
    lendFieldErrors.value = err.fieldErrors || {}
  }
}

async function returnLoan(loanId) {
  try {
    await apiRequest(`/api/loans/${loanId}/return`, { method: 'POST' })
    await loadGame()
  } catch (err) {
    alert(err.message)
  }
}

onMounted(loadGame)
</script>

<template>
  <div>
    <RouterLink to="/">&larr; Back to catalog</RouterLink>

    <p v-if="loadError">{{ loadError }}</p>
    <p v-else-if="!game">Loading...</p>

    <div v-else>
      <h1>{{ game.title }}</h1>
      <p>SKU: {{ game.sku }}</p>
      <p>{{ game.copies_available }} / {{ game.copies_owned }} available</p>

      <section>
        <h2>Edit Game</h2>
        <form @submit.prevent="saveGame">
          <div>
            <label>Title</label>
            <input v-model="editForm.title" />
            <p v-if="editFieldErrors.title">{{ editFieldErrors.title }}</p>
          </div>

          <div>
            <label>Category</label>
            <select v-model="editForm.category">
              <option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
            </select>
            <p v-if="editFieldErrors.category">{{ editFieldErrors.category }}</p>
          </div>

          <div>
            <label>Copies Owned</label>
            <input v-model.number="editForm.copies_owned" type="number" />
            <p v-if="editFieldErrors.copies_owned">{{ editFieldErrors.copies_owned }}</p>
          </div>

          <div>
            <label>Min Players</label>
            <input v-model.number="editForm.min_players" type="number" />
            <p v-if="editFieldErrors.min_players">{{ editFieldErrors.min_players }}</p>
          </div>

          <div>
            <label>Max Players</label>
            <input v-model.number="editForm.max_players" type="number" />
            <p v-if="editFieldErrors.max_players">{{ editFieldErrors.max_players }}</p>
          </div>

          <div>
            <label>Playtime (min)</label>
            <input v-model.number="editForm.playtime_minutes" type="number" />
            <p v-if="editFieldErrors.playtime_minutes">{{ editFieldErrors.playtime_minutes }}</p>
          </div>

          <div>
            <label>Min Age</label>
            <input v-model.number="editForm.min_age" type="number" />
            <p v-if="editFieldErrors.min_age">{{ editFieldErrors.min_age }}</p>
          </div>

          <button type="submit">Save Changes</button>
          <span v-if="editSuccess">{{ editSuccess }}</span>
          <p v-if="editError && !Object.keys(editFieldErrors).length">{{ editError }}</p>
        </form>
      </section>

      <section>
        <h2>Lend a Copy</h2>
        <form @submit.prevent="lendCopy">
          <div>
            <label>Borrower Name</label>
            <input v-model="borrowerName" placeholder="e.g. Alex" />
            <p v-if="lendFieldErrors.borrower_name">{{ lendFieldErrors.borrower_name }}</p>
          </div>

          <div>
            <label>Due Date (optional)</label>
            <input v-model="dueAt" type="date" />
            <p v-if="lendFieldErrors.due_at">{{ lendFieldErrors.due_at }}</p>
          </div>

          <button type="submit" :disabled="game.copies_available === 0">Lend</button>
        </form>
        <p v-if="lendError && !Object.keys(lendFieldErrors).length">{{ lendError }}</p>
      </section>

      <section>
        <h2>Active Loans ({{ game.active_loans.length }})</h2>
        <p v-if="!game.active_loans.length">No active loans.</p>
        <ul v-else>
          <li v-for="loan in game.active_loans" :key="loan.id">
            <span>
              {{ loan.borrower_name }} — Borrowed {{ loan.borrowed_at }}, Due {{ loan.due_at }}
              <strong v-if="loan.is_overdue"> (Overdue)</strong>
            </span>
            <button @click="returnLoan(loan.id)">Return</button>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>
