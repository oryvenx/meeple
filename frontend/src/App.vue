<template>
  <div class="min-h-screen">
    <header class="border-b-4 border-lime-500 bg-slate-800 px-4 py-4 sm:px-8 lg:px-16">
      <RouterLink
        class="text-xl font-bold text-white no-underline transition-colors hover:text-lime-300 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-current"
        to="/"
      >
        Meeple Library
      </RouterLink>
    </header>
    <main class="mx-auto w-full max-w-6xl px-4 py-8">
      <RouterView />
    </main>
  </div>
</template>
