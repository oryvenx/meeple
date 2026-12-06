<script setup>
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { apiRequest } from "../api";
import '../style.css'

const route = useRoute();
const router = useRouter();

const categories = ["strategy", "family", "party", "cooperative", "card"];

const result = ref({ items: [], total: 0, total_pages: 1 });
const loading = ref(false);
const error = ref("");

const search = ref("");
const category = ref("");
const players = ref("");
const page = computed(() => Number(route.query.page) || 1);

async function fetchGames() {
  loading.value = true;
  error.value = "";
  try {
    const params = new URLSearchParams({
      ...route.query,
      page: page.value,
      page_size: 6,
    });
    result.value = await apiRequest(`/api/games?${params}`);
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}

function updateUrl(newPage) {
  router.push({
    query: {
      search: search.value || undefined,
      category: category.value || undefined,
      players: players.value || undefined,
      page: newPage > 1 ? newPage : undefined,
    },
  });
}

// The URL is the source of truth: fill the form from it, then load the games
watch(
  () => route.query,
  (q) => {
    search.value = q.search || "";
    category.value = q.category || "";
    players.value = q.players || "";
    fetchGames();
  },
  { immediate: true },
);
</script>

<template>
  <div class="mx-auto max-w-4xl p-6">
    <h1 class="mb-6 text-3xl font-bold text-gray-900">Catalog</h1>

    <form
      class="mb-6 flex flex-wrap items-end gap-4"
      @submit.prevent="updateUrl(1)"
    >
      <label class="flex flex-col text-sm font-medium text-gray-700"
        >Search
        <input
          v-model="search"
          type="text"
          placeholder="Game title..."
          class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal"
      /></label>

      <label class="flex flex-col text-sm font-medium text-gray-700">
        Category
        <select
          v-model="category"
          class="mt-1 rounded border border-gray-300 px-3 py-2 text-base font-normal"
          @change="updateUrl(1)"
        >
          <option value="">All</option>
          <option v-for="c in categories" :key="c" :value="c">{{ c }}</option>
        </select>
      </label>

      <label class="flex flex-col text-sm font-medium text-gray-700"
        >Players
        <input
          v-model="players"
          type="number"
          min="1"
          max="20"
          placeholder="Any"
          class="mt-1 w-24 rounded border border-gray-300 px-3 py-2 text-base font-normal"
      /></label>

      <button
        type="submit"
        class="rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700"
      >
        Filter
      </button>
    </form>

    <p v-if="error" class="mb-4 rounded bg-red-100 p-3 text-red-700">
      {{ error }}
    </p>
    <p v-else-if="loading" class="mb-4 text-gray-500">Loading games...</p>
    <ul v-else class="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <li
        v-for="game in result.items"
        :key="game.id"
        class="rounded border border-gray-200 shadow-sm hover:shadow-md"
      >
        <RouterLink
          :to="`/games/${game.id}`"
          class="block p-4 text-gray-900 no-underline"
        >
          <h2 class="mb-2 text-lg font-semibold">
            {{ game.title }} ({{ game.category }})
          </h2>
          <p class="text-sm text-gray-600">
            {{ game.min_players }}-{{ game.max_players }} players |
            {{ game.playtime_minutes }} min
          </p>
          <p class="text-sm text-gray-600">
            {{ game.copies_available }} / {{ game.copies_owned }} available
          </p>
        </RouterLink>
      </li>
    </ul>

    <div class="flex items-center justify-between gap-4">
      <span class="text-sm text-gray-600">{{ result.total }} games total</span>
      <button
        :disabled="page <= 1"
        class="rounded bg-blue-600 px-3 py-1 text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
        @click="updateUrl(page - 1)"
      >
        Prev
      </button>
      <span class="text-sm text-gray-700"
        >Page {{ page }} / {{ result.total_pages }}</span
      >
      <button
        :disabled="page >= result.total_pages"
        class="rounded bg-blue-600 px-3 py-1 text-white hover:bg-blue-700 disabled:cursor-not-allowed disabled:opacity-50"
        @click="updateUrl(page + 1)"
      >
        Next
      </button>
    </div>
  </div>
</template>
