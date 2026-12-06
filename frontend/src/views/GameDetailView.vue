<script setup>
import { ref, onMounted } from "vue";
import { useRoute } from "vue-router";
import { apiRequest } from "../api";
import '../style.css'

const route = useRoute();
const gameUrl = `/api/games/${route.params.id}`;

const game = ref(null);
const loadError = ref("");

const categories = ["strategy", "family", "party", "cooperative", "card"];
const numberFields = [
  { key: "copies_owned", label: "Copies Owned" },
  { key: "min_players", label: "Min Players" },
  { key: "max_players", label: "Max Players" },
  { key: "playtime_minutes", label: "Playtime (min)" },
  { key: "min_age", label: "Min Age" },
];

const editForm = ref({});
const editError = ref("");
const editFieldErrors = ref({});
const editSuccess = ref("");

const borrowerName = ref("");
const dueAt = ref("");
const lendError = ref("");
const lendFieldErrors = ref({});

async function loadGame() {
  loadError.value = "";
  try {
    const data = await apiRequest(gameUrl);
    game.value = data;
    editForm.value = {
      title: data.title,
      category: data.category,
      min_players: data.min_players,
      max_players: data.max_players,
      playtime_minutes: data.playtime_minutes,
      min_age: data.min_age,
      copies_owned: data.copies_owned,
    };
  } catch (err) {
    loadError.value = err.message;
  }
}

async function saveGame() {
  editError.value = "";
  editFieldErrors.value = {};
  editSuccess.value = "";
  try {
    await apiRequest(gameUrl, {
      method: "PATCH",
      body: JSON.stringify(editForm.value),
    });
    editSuccess.value = "Saved!";
    await loadGame();
  } catch (err) {
    editError.value = err.message;
    editFieldErrors.value = err.fieldErrors || {};
  }
}

async function lendCopy() {
  lendError.value = "";
  lendFieldErrors.value = {};
  try {
    await apiRequest(`${gameUrl}/loans`, {
      method: "POST",
      body: JSON.stringify({
        borrower_name: borrowerName.value,
        due_at: dueAt.value || undefined,
      }),
    });
    borrowerName.value = "";
    dueAt.value = "";
    await loadGame();
  } catch (err) {
    lendError.value = err.message;
    lendFieldErrors.value = err.fieldErrors || {};
  }
}

async function returnLoan(loanId) {
  try {
    await apiRequest(`/api/loans/${loanId}/return`, { method: "POST" });
    await loadGame();
  } catch (err) {
    alert(err.message);
  }
}

onMounted(loadGame);
</script>

<template>
  <div class="mx-auto max-w-3xl p-6">
    <RouterLink to="/" class="mb-4 inline-block text-blue-600 hover:underline">&larr; Back to catalog</RouterLink>

    <p v-if="loadError" class="mb-4 rounded bg-red-100 p-3 text-red-700">{{ loadError }}</p>
    <p v-else-if="!game" class="text-gray-500">Loading...</p>

    <div v-else>
      <h1 class="mb-2 text-3xl font-bold text-gray-900">{{ game.title }}</h1>
      <p class="text-sm text-gray-600">SKU: {{ game.sku }}</p>
      <p class="mb-6 text-sm text-gray-600">{{ game.copies_available }} / {{ game.copies_owned }} available</p>

      <section class="mb-6 rounded border border-gray-200 p-4 shadow-sm">
        <h2 class="mb-4 text-xl font-semibold text-gray-900">Edit Game</h2>
        <form class="flex flex-col gap-4" @submit.prevent="saveGame">
          <div>
            <label class="flex flex-col text-sm font-medium text-gray-700">Title <input v-model="editForm.title" class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal" /></label>
            <p v-if="editFieldErrors.title" class="mt-1 text-sm text-red-600">{{ editFieldErrors.title }}</p>
          </div>

          <div>
            <label class="flex flex-col text-sm font-medium text-gray-700">
              Category
              <select v-model="editForm.category" class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal">
                <option v-for="c in categories" :key="c" :value="c">
                  {{ c }}
                </option>
              </select>
            </label>
            <p v-if="editFieldErrors.category" class="mt-1 text-sm text-red-600">
              {{ editFieldErrors.category }}
            </p>
          </div>

          <div v-for="field in numberFields" :key="field.key">
            <label class="flex flex-col text-sm font-medium text-gray-700"
              >{{ field.label }}
              <input v-model.number="editForm[field.key]" type="number" class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal"
            /></label>
            <p v-if="editFieldErrors[field.key]" class="mt-1 text-sm text-red-600">
              {{ editFieldErrors[field.key] }}
            </p>
          </div>

          <div class="flex items-center gap-4">
            <button type="submit" class="rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700">Save Changes</button>
            <span v-if="editSuccess" class="text-sm text-green-600">{{ editSuccess }}</span>
          </div>
          <p v-if="editError && !Object.keys(editFieldErrors).length" class="rounded bg-red-100 p-3 text-red-700">
            {{ editError }}
          </p>
        </form>
      </section>

      <section class="mb-6 rounded border border-gray-200 p-4 shadow-sm">
        <h2 class="mb-4 text-xl font-semibold text-gray-900">Lend a Copy</h2>
        <form class="flex flex-col gap-4" @submit.prevent="lendCopy">
          <div>
            <label class="flex flex-col text-sm font-medium text-gray-700"
              >Borrower Name
              <input v-model="borrowerName" placeholder="e.g. Alex" class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal"
            /></label>
            <p v-if="lendFieldErrors.borrower_name" class="mt-1 text-sm text-red-600">
              {{ lendFieldErrors.borrower_name }}
            </p>
          </div>

          <div>
            <label class="flex flex-col text-sm font-medium text-gray-700"
              >Due Date (optional) <input v-model="dueAt" type="date" class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal"
            /></label>
            <p v-if="lendFieldErrors.due_at" class="mt-1 text-sm text-red-600">{{ lendFieldErrors.due_at }}</p>
          </div>

          <button type="submit" :disabled="game.copies_available === 0" class="self-start rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50">
            Lend
          </button>
          <p v-if="lendError && !Object.keys(lendFieldErrors).length" class="rounded bg-red-100 p-3 text-red-700">
            {{ lendError }}
          </p>
        </form>
      </section>

      <section class="rounded border border-gray-200 p-4 shadow-sm">
        <h2 class="mb-4 text-xl font-semibold text-gray-900">Active Loans ({{ game.active_loans.length }})</h2>
        <p v-if="!game.active_loans.length" class="text-gray-500">No active loans.</p>
        <ul v-else class="flex flex-col gap-2">
          <li v-for="loan in game.active_loans" :key="loan.id" class="flex items-center justify-between gap-4 rounded border border-gray-200 p-3">
            <span class="text-sm text-gray-700">
              {{ loan.borrower_name }} — Borrowed {{ loan.borrowed_at }}, Due
              {{ loan.due_at }}
              <strong v-if="loan.is_overdue" class="text-red-600"> (Overdue)</strong>
            </span>
            <button class="rounded bg-blue-600 px-3 py-1 text-white hover:bg-blue-700" @click="returnLoan(loan.id)">Return</button>
          </li>
        </ul>
      </section>
    </div>
  </div>
</template>
