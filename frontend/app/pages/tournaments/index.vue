<template>
  <div class="tournaments-page" :class="{ 'tournaments-page-dark': isDark }">
    <UPageHero
      :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
      title="Tournaments"
      description="Register for open tournaments, follow active brackets, and review completed winners."
    >
      <template #top>
        <HeroBackground />
      </template>
    </UPageHero>

    <UContainer class="py-8 sm:py-10">
      <div class="mb-4 flex items-center justify-between">
      <UButton
        icon="i-lucide-arrow-left"
        label="Back"
        color="neutral"
        variant="ghost"
        @click="$router.back()"
      />
      <button
        v-if="isStaff"
        class="action-button"
        type="button"
        @click="toggleCreateForm"
      >
        {{ showCreateForm ? 'Close creator' : 'Create tournament' }}
      </button>
    </div>

    <div class="flex flex-col gap-6">
      <section v-if="isStaff && showCreateForm" class="state-card create-card">
        <div class="create-card-header">
          <div>
            <p class="state-title">Create tournament</p>
            <p class="state-copy">Admins can create a bracket and open it for player registration.</p>
          </div>
        </div>

        <div class="create-grid">
          <label class="create-field">
            <span class="meta-label">Name</span>
            <input
              v-model.trim="createForm.name"
              class="create-input"
              type="text"
              maxlength="128"
              placeholder="Weekend Cup"
            >
          </label>

          <label class="create-field">
            <span class="meta-label">Minimum players</span>
            <select v-model.number="createForm.min_players" class="create-input">
              <option v-for="count in playerCountOptions" :key="`min-${count}`" :value="count">{{ count }}</option>
            </select>
          </label>

          <label class="create-field">
            <span class="meta-label">Maximum players</span>
            <select v-model.number="createForm.max_players" class="create-input">
              <option
                v-for="count in maxPlayerOptions"
                :key="`max-${count}`"
                :value="count"
              >
                {{ count }}
              </option>
            </select>
          </label>

          <label class="create-field">
            <span class="meta-label">Start mode</span>
            <select v-model="createForm.start_mode" class="create-input">
              <option value="manual">Manual</option>
              <option value="auto">Auto</option>
            </select>
          </label>

          <label class="create-field">
            <span class="meta-label">Seed mode</span>
            <select v-model="createForm.seed_mode" class="create-input">
              <option value="join_order">Join order</option>
              <option value="random">Random</option>
            </select>
          </label>
        </div>

        <div class="card-actions">
          <button
            class="action-button action-button-secondary"
            type="button"
            :disabled="isCreatingTournament"
            @click="closeCreateForm"
          >
            Cancel
          </button>
          <button
            class="action-button"
            type="button"
            :disabled="isCreatingTournament || !canCreateTournament"
            @click="createTournament"
          >
            {{ isCreatingTournament ? 'Creating…' : 'Create tournament' }}
          </button>
        </div>
      </section>

      <div v-if="errorMessage" class="state-card state-card-error">
        <p class="state-title">Could not load tournaments</p>
        <p class="state-copy">{{ errorMessage }}</p>
        <button class="action-button" type="button" @click="loadTournaments">Try again</button>
      </div>

      <div v-else-if="isLoading" class="state-card">
        <p class="state-title">Loading tournaments…</p>
        <p class="state-copy">Fetching the latest tournament list.</p>
      </div>

      <div v-else-if="tournaments.length === 0" class="state-card">
        <p class="state-title">No tournaments available</p>
        <p class="state-copy">Tournaments appear here after an admin creates one.</p>
      </div>

      <div v-else class="tournament-grid">
        <article v-for="tournament in tournaments" :key="tournament.id" class="tournament-card">
          <div class="tournament-card-header">
            <div>
              <p class="card-eyebrow">Tournament #{{ tournament.id }}</p>
              <h2>{{ tournament.name }}</h2>
            </div>
            <span class="status-pill" :class="statusClass(tournament.status)">
              {{ statusLabel(tournament.status) }}
            </span>
          </div>

          <div class="meta-grid">
            <div class="meta-item">
              <span class="meta-label">Registered</span>
              <span>{{ tournament.registered_count }} / {{ tournament.max_players }}</span>
            </div>
            <div class="meta-item">
              <span class="meta-label">Minimum</span>
              <span>{{ tournament.min_players }} players</span>
            </div>
            <div class="meta-item">
              <span class="meta-label">Start mode</span>
              <span>{{ startModeLabel(tournament.start_mode) }}</span>
            </div>
            <div class="meta-item">
              <span class="meta-label">Seed mode</span>
              <span>{{ seedModeLabel(tournament.seed_mode) }}</span>
            </div>
          </div>

          <p class="registration-note" v-if="tournament.is_registered">
            You are currently registered for this tournament.
          </p>

          <div class="card-actions">
            <NuxtLink class="action-button action-button-secondary" :to="`/tournaments/${tournament.id}`">
              View bracket
            </NuxtLink>
            <button
              v-if="isLoggedIn && tournament.status === 'open' && tournament.is_registered"
              class="action-button action-button-secondary"
              type="button"
              :disabled="pendingTournamentId === tournament.id"
              @click="unregisterTournament(tournament.id)"
            >
              {{ pendingTournamentId === tournament.id ? 'Leaving…' : 'Unregister' }}
            </button>
            <button
              v-else-if="tournament.status === 'open'"
              class="action-button"
              type="button"
              :disabled="!isLoggedIn || !tournament.can_register || pendingTournamentId === tournament.id"
              @click="registerTournament(tournament.id)"
            >
              {{ pendingTournamentId === tournament.id ? 'Joining…' : 'Register' }}
            </button>
          </div>

          <p v-if="!isLoggedIn && tournament.status === 'open'" class="hint-copy">
            Log in to register for this tournament.
          </p>
        </article>
      </div>
      </div>
    </UContainer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import {
  apiCreateTournament,
  apiListTournaments,
  apiRegisterTournament,
  apiUnregisterTournament,
  type TournamentCreatePayload,
  type TournamentSummary
} from '@/services/tournaments'
import { useUserStore } from '@/stores/user'

const userStore = useUserStore()
const toast = useToast()
const router = useRouter()
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')

const playerCountOptions = [4, 8, 16, 32, 64] as const

const tournaments = ref<TournamentSummary[]>([])
const isLoading = ref(true)
const errorMessage = ref<string | null>(null)
const pendingTournamentId = ref<number | null>(null)
const isCreatingTournament = ref(false)
const showCreateForm = ref(false)
const createForm = reactive<TournamentCreatePayload>({
  name: '',
  min_players: 4,
  max_players: 8,
  start_mode: 'manual',
  seed_mode: 'join_order'
})

const isLoggedIn = computed(() => Boolean(userStore.getToken))
const isStaff = computed(() => Boolean(userStore.getUser.is_staff))
const maxPlayerOptions = computed(() =>
  playerCountOptions.filter((count) => count >= createForm.min_players)
)
const canCreateTournament = computed(() =>
  createForm.name.trim().length > 0 && createForm.min_players <= createForm.max_players
)

function resetCreateForm() {
  createForm.name = ''
  createForm.min_players = 4
  createForm.max_players = 8
  createForm.start_mode = 'manual'
  createForm.seed_mode = 'join_order'
}

function closeCreateForm() {
  showCreateForm.value = false
  resetCreateForm()
}

function toggleCreateForm() {
  if (showCreateForm.value) {
    closeCreateForm()
    return
  }
  showCreateForm.value = true
}

function statusLabel(status: TournamentSummary['status']) {
  switch (status) {
    case 'open':
      return 'Open'
    case 'in_progress':
      return 'In progress'
    case 'finished':
      return 'Finished'
  }
}

watch(
  () => createForm.min_players,
  (nextMinPlayers) => {
    if (createForm.max_players < nextMinPlayers) {
      createForm.max_players = nextMinPlayers
    }
  }
)

function statusClass(status: TournamentSummary['status']) {
  return `status-${status}`
}

function startModeLabel(mode: TournamentSummary['start_mode']) {
  return mode === 'auto' ? 'Auto start' : 'Manual start'
}

function seedModeLabel(mode: TournamentSummary['seed_mode']) {
  return mode === 'random' ? 'Random' : 'Join order'
}

async function loadTournaments() {
  isLoading.value = true
  errorMessage.value = null
  try {
    tournaments.value = await apiListTournaments(userStore.getToken || undefined)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Could not load tournaments.'
  } finally {
    isLoading.value = false
  }
}

async function registerTournament(id: number) {
  if (!userStore.getToken) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before registering for tournaments.',
      color: 'warning',
      duration: 5000
    })
    return
  }

  pendingTournamentId.value = id
  try {
    await apiRegisterTournament(id, userStore.getToken)
    toast.add({
      title: 'Registered',
      description: 'You are now registered for the tournament.',
      color: 'success',
      duration: 4000
    })
    await loadTournaments()
  } catch (error) {
    toast.add({
      title: 'Registration failed',
      description: error instanceof Error ? error.message : 'Could not register for the tournament.',
      color: 'error',
      duration: 6000
    })
  } finally {
    pendingTournamentId.value = null
  }
}

async function unregisterTournament(id: number) {
  if (!userStore.getToken) return

  pendingTournamentId.value = id
  try {
    await apiUnregisterTournament(id, userStore.getToken)
    toast.add({
      title: 'Registration removed',
      description: 'You are no longer registered for the tournament.',
      color: 'success',
      duration: 4000
    })
    await loadTournaments()
  } catch (error) {
    toast.add({
      title: 'Could not leave tournament',
      description: error instanceof Error ? error.message : 'Could not leave the tournament.',
      color: 'error',
      duration: 6000
    })
  } finally {
    pendingTournamentId.value = null
  }
}

async function createTournament() {
  if (!userStore.getToken || !isStaff.value || !canCreateTournament.value) return

  isCreatingTournament.value = true
  try {
    const createdTournament = await apiCreateTournament(
      {
        name: createForm.name.trim(),
        min_players: createForm.min_players,
        max_players: createForm.max_players,
        start_mode: createForm.start_mode,
        seed_mode: createForm.seed_mode
      },
      userStore.getToken
    )
    toast.add({
      title: 'Tournament created',
      description: `${createdTournament.name} is now open for registration.`,
      color: 'success',
      duration: 4000
    })
    closeCreateForm()
    await loadTournaments()
    await router.push(`/tournaments/${createdTournament.id}`)
  } catch (error) {
    toast.add({
      title: 'Could not create tournament',
      description: error instanceof Error ? error.message : 'Tournament creation failed.',
      color: 'error',
      duration: 6000
    })
  } finally {
    isCreatingTournament.value = false
  }
}

onMounted(() => {
  void (async () => {
    await userStore.setTokenRetrieveProfile()
    await loadTournaments()
  })()
})
</script>

<style scoped>
.tournaments-page {
  --page-text-heading: #182130;
  --page-text-muted: #5e6b82;
  --page-text-subtle: #7f8aa3;
  --surface-border: #d8deec;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --control-border: #ccd6e4;
  --control-bg: #eef2ff;
  --control-hover: #e2e8ff;
  --control-text: #243041;
  --focus-border: #667eea;
  --error-border: #f1b8c0;
  --status-open: #1f7a52;
  --status-progress: #9a6700;
  --status-finished: #6a4fb0;
  color: var(--page-text-heading);
}

.tournaments-page-dark {
  --page-text-heading: #f4f4ff;
  --page-text-muted: #9b9bc7;
  --page-text-subtle: #6e6ea0;
  --surface-border: #1a1a2e;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.85);
  --control-border: #2e2e56;
  --control-bg: #1d1d38;
  --control-hover: #26264a;
  --control-text: #f0f0ff;
  --focus-border: #6e6ea0;
  --error-border: #4a1f2c;
  --status-open: #8ee4bf;
  --status-progress: #ffd166;
  --status-finished: #cdb4ff;
}

.card-eyebrow {
  margin: 0;
  color: var(--page-text-subtle);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
}

.tournament-card h2 {
  margin: 8px 0;
  color: var(--page-text-heading);
}

.state-copy,
.registration-note,
.hint-copy {
  margin: 0;
  color: var(--page-text-muted);
  line-height: 1.5;
}

.action-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10px 14px;
  border: 1px solid var(--control-border);
  border-radius: 10px;
  background: var(--control-bg);
  color: var(--control-text);
  font-family: monospace;
  font-size: 13px;
  text-decoration: none;
  cursor: pointer;
}

.action-button:hover {
  background: var(--control-hover);
}

.action-button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.action-button-secondary {
  background: transparent;
}

.state-card,
.tournament-card {
  padding: 22px;
  border: 1px solid var(--surface-border);
  border-radius: 14px;
  background: var(--surface-bg);
  color: var(--control-text);
}

.create-card {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.create-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
}

.create-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.create-input {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid var(--control-border);
  border-radius: 10px;
  background: var(--surface-bg-soft);
  color: var(--control-text);
  font-family: monospace;
  font-size: 13px;
}

.create-input:focus {
  outline: 1px solid var(--focus-border);
  border-color: var(--focus-border);
}

.state-card-error {
  border-color: var(--error-border);
}

.state-title {
  margin: 0 0 8px;
  font-size: 20px;
}

.tournament-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 16px;
}

.tournament-card {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.tournament-card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
}

.status-pill {
  display: inline-flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 999px;
  border: 1px solid;
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.status-open {
  border-color: color-mix(in srgb, var(--status-open) 45%, transparent);
  color: var(--status-open);
}

.status-in_progress {
  border-color: color-mix(in srgb, var(--status-progress) 45%, transparent);
  color: var(--status-progress);
}

.status-finished {
  border-color: color-mix(in srgb, var(--status-finished) 45%, transparent);
  color: var(--status-finished);
}

.meta-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.meta-item {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 10px 12px;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  background: var(--surface-bg-soft);
}

.meta-label {
  color: var(--page-text-subtle);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

@media (max-width: 768px) {
  .tournament-card-header {
    flex-direction: column;
  }

  .meta-grid {
    grid-template-columns: 1fr;
  }
}
</style>
