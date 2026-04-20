<template>
  <div class="tournament-detail-page">
    <section class="tournament-detail-shell">
      <div class="detail-header-card">
        <div>
          <p class="page-eyebrow">Tournament detail</p>
          <h1 v-if="tournament">{{ tournament.name }}</h1>
          <h1 v-else>Tournament</h1>
          <p class="page-copy">
            Review the bracket, current registrations, and your participation state.
          </p>
        </div>
        <NuxtLink to="/tournaments" class="nav-link">Back to tournaments</NuxtLink>
      </div>

      <div v-if="errorMessage" class="state-card state-card-error">
        <p class="state-title">Could not load tournament</p>
        <p class="state-copy">{{ errorMessage }}</p>
        <button class="action-button" type="button" @click="loadTournament">Try again</button>
      </div>

      <div v-else-if="isLoading" class="state-card">
        <p class="state-title">Loading bracket…</p>
        <p class="state-copy">Fetching tournament detail and current bracket state.</p>
      </div>

      <template v-else-if="tournament">
        <div class="detail-overview">
          <article class="overview-card overview-card-primary">
            <div class="overview-topline">
              <span class="status-pill" :class="statusClass(tournament.status)">
                {{ statusLabel(tournament.status) }}
              </span>
              <span class="overview-subtle">Tournament #{{ tournament.id }}</span>
            </div>
            <div class="overview-grid">
              <div class="overview-item">
                <span class="meta-label">Players</span>
                <strong>{{ tournament.registered_count }} / {{ tournament.max_players }}</strong>
              </div>
              <div class="overview-item">
                <span class="meta-label">Minimum</span>
                <strong>{{ tournament.min_players }}</strong>
              </div>
              <div class="overview-item">
                <span class="meta-label">Start mode</span>
                <strong>{{ startModeLabel(tournament.start_mode) }}</strong>
              </div>
              <div class="overview-item">
                <span class="meta-label">Seed mode</span>
                <strong>{{ seedModeLabel(tournament.seed_mode) }}</strong>
              </div>
            </div>
            <p v-if="winnerEntryLabel" class="winner-copy">
              Winner: <strong>{{ winnerEntryLabel }}</strong>
            </p>
          </article>

          <article class="overview-card">
            <p class="card-title">Registration</p>
            <p class="state-copy">
              <template v-if="tournament.status === 'open'">
                Registration is open while the tournament is filling.
              </template>
              <template v-else-if="tournament.status === 'in_progress'">
                Registration is closed. Matches are currently being played.
              </template>
              <template v-else>
                This tournament is complete.
              </template>
            </p>
            <div class="card-actions">
              <button
                v-if="assignedMatchId !== null"
                class="action-button"
                type="button"
                :disabled="isLaunchingMatch || isMutating"
                @click="playAssignedMatch"
              >
                {{ isLaunchingMatch ? 'Opening match…' : `Play assigned match #${assignedMatchId}` }}
              </button>
              <button
                v-if="isStaff && tournament.status === 'open'"
                class="action-button"
                type="button"
                :disabled="!tournament.can_start || isMutating || isLaunchingMatch"
                @click="startTournament"
              >
                {{ isMutating ? 'Starting…' : 'Start tournament' }}
              </button>
              <button
                v-if="isLoggedIn && tournament.status === 'open' && tournament.is_registered"
                class="action-button action-button-secondary"
                type="button"
                :disabled="isMutating || isLaunchingMatch"
                @click="unregister"
              >
                {{ isMutating ? 'Leaving…' : 'Unregister' }}
              </button>
              <button
                v-else-if="tournament.status === 'open'"
                class="action-button"
                type="button"
                :disabled="!isLoggedIn || !tournament.can_register || isMutating || isLaunchingMatch"
                @click="register"
              >
                {{ isMutating ? 'Joining…' : 'Register' }}
              </button>
            </div>
            <p v-if="!isLoggedIn && tournament.status === 'open'" class="hint-copy">
              Log in to register for this tournament.
            </p>
            <p v-if="myEntrySummary" class="personal-copy">
              {{ myEntrySummary }}
            </p>
          </article>
        </div>

        <section class="content-card">
          <div class="section-header">
            <h2>Registered players</h2>
            <span class="section-meta">{{ tournament.entries.length }} total entries</span>
          </div>
          <div v-if="tournament.entries.length === 0" class="empty-inline">
            No players have registered yet.
          </div>
          <div v-else class="entries-list">
            <article v-for="entry in tournament.entries" :key="entry.id" class="entry-card">
              <div>
                <p class="entry-name">{{ entry.user.username }}</p>
                <p class="entry-meta">Status: {{ entryStatusLabel(entry.status) }}</p>
              </div>
              <div class="entry-side">
                <span class="entry-seed">Seed {{ entry.seed ?? '—' }}</span>
                <span class="entry-match" v-if="entry.match_id">Match #{{ entry.match_id }}</span>
              </div>
            </article>
          </div>
        </section>

        <section class="content-card">
          <div class="section-header">
            <h2>Bracket</h2>
            <span class="section-meta">
              {{ tournament.bracket.length > 0 ? `${tournament.bracket.length} rounds` : 'Not generated yet' }}
            </span>
          </div>
          <div v-if="tournament.bracket.length === 0" class="empty-inline">
            The bracket will appear once the tournament starts.
          </div>
          <div v-else class="bracket-grid">
            <div v-for="round in tournament.bracket" :key="round.round" class="round-column">
              <div class="round-header">Round {{ round.round }}</div>
              <article v-for="match in round.matches" :key="match.id" class="match-card">
                <div class="match-headline">
                  <span>Match #{{ match.id }}</span>
                  <span class="match-status">{{ matchStatusLabel(match.status) }}</span>
                </div>
                <div class="participant-list">
                  <div
                    v-for="slot in normalizedParticipants(match.participants)"
                    :key="slot.key"
                    class="participant-row"
                    :class="{
                      'participant-row-empty': !slot.participant,
                      'participant-row-winner': slot.participant?.result === 'win'
                    }"
                  >
                    <span class="participant-name">{{ slot.participant?.username ?? 'TBD' }}</span>
                    <span class="participant-score">{{ slot.participant?.score ?? '—' }}</span>
                  </div>
                </div>
              </article>
            </div>
          </div>
        </section>
      </template>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import {
  apiCreateTournamentMatchRoom,
  apiStartTournament,
  apiGetTournament,
  apiRegisterTournament,
  apiUnregisterTournament,
  type TournamentBracketParticipant,
  type TournamentDetail,
  type TournamentEntry,
  type TournamentSummary
} from '@/services/tournaments'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const toast = useToast()
const userStore = useUserStore()

const tournament = ref<TournamentDetail | null>(null)
const isLoading = ref(true)
const isMutating = ref(false)
const isLaunchingMatch = ref(false)
const errorMessage = ref<string | null>(null)

const tournamentId = computed(() => Number(route.params.id))
const isLoggedIn = computed(() => Boolean(userStore.getToken))
const isStaff = computed(() => Boolean(userStore.getUser.is_staff))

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

function statusClass(status: TournamentSummary['status']) {
  return `status-${status}`
}

function entryStatusLabel(status: TournamentEntry['status']) {
  switch (status) {
    case 'queued':
      return 'Queued'
    case 'assigned':
      return 'Assigned'
    case 'eliminated':
      return 'Eliminated'
    case 'won':
      return 'Won'
  }
}

function startModeLabel(mode: TournamentSummary['start_mode']) {
  return mode === 'auto' ? 'Auto start' : 'Manual start'
}

function seedModeLabel(mode: TournamentSummary['seed_mode']) {
  return mode === 'random' ? 'Random' : 'Join order'
}

function matchStatusLabel(status: string) {
  return status.replace(/_/g, ' ')
}

function normalizedParticipants(participants: TournamentBracketParticipant[]) {
  const byTeam = new Map(participants.map((participant) => [participant.team, participant]))
  return [1, 2].map((team) => ({
    key: `${team}-${byTeam.get(team)?.participant_id ?? 'empty'}`,
    participant: byTeam.get(team) ?? null
  }))
}

const myEntry = computed(() => {
  if (!tournament.value || userStore.getUser.id === -1) return null
  return tournament.value.entries.find((entry) => entry.user.id === userStore.getUser.id) ?? null
})

const myEntrySummary = computed(() => {
  if (!myEntry.value) return null
  const bits = [`Your status: ${entryStatusLabel(myEntry.value.status)}`]
  if (myEntry.value.seed !== null) {
    bits.push(`Seed ${myEntry.value.seed}`)
  }
  if (myEntry.value.match_id) {
    bits.push(`Match #${myEntry.value.match_id}`)
  }
  return bits.join(' · ')
})

const assignedMatchId = computed(() => {
  if (!myEntry.value || tournament.value?.status !== 'in_progress') return null
  if (myEntry.value.status !== 'assigned' || myEntry.value.match_id === null) return null
  return myEntry.value.match_id
})

const winnerEntryLabel = computed(() => {
  if (!tournament.value || tournament.value.winner_entry_id === null) return null
  return tournament.value.entries.find((entry) => entry.id === tournament.value?.winner_entry_id)?.user.username ?? null
})

async function loadTournament() {
  if (!Number.isFinite(tournamentId.value)) {
    errorMessage.value = 'Tournament id is invalid.'
    isLoading.value = false
    return
  }

  isLoading.value = true
  errorMessage.value = null
  try {
    tournament.value = await apiGetTournament(tournamentId.value, userStore.getToken || undefined)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Could not load tournament.'
  } finally {
    isLoading.value = false
  }
}

async function register() {
  if (!userStore.getToken) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before registering for tournaments.',
      color: 'warning'
    })
    return
  }

  isMutating.value = true
  try {
    await apiRegisterTournament(tournamentId.value, userStore.getToken)
    toast.add({
      title: 'Registered',
      description: 'You are now registered for the tournament.',
      color: 'success'
    })
    await loadTournament()
  } catch (error) {
    toast.add({
      title: 'Registration failed',
      description: error instanceof Error ? error.message : 'Could not register for the tournament.',
      color: 'error'
    })
  } finally {
    isMutating.value = false
  }
}

async function unregister() {
  if (!userStore.getToken) return

  isMutating.value = true
  try {
    await apiUnregisterTournament(tournamentId.value, userStore.getToken)
    toast.add({
      title: 'Registration removed',
      description: 'You are no longer registered for the tournament.',
      color: 'success'
    })
    await loadTournament()
  } catch (error) {
    toast.add({
      title: 'Could not leave tournament',
      description: error instanceof Error ? error.message : 'Could not leave the tournament.',
      color: 'error'
    })
  } finally {
    isMutating.value = false
  }
}

async function startTournament() {
  if (!userStore.getToken || !isStaff.value) {
    return
  }

  isMutating.value = true
  try {
    tournament.value = await apiStartTournament(tournamentId.value, userStore.getToken)
    toast.add({
      title: 'Tournament started',
      description: 'Bracket generation completed and matches are now assigned.',
      color: 'success'
    })
  } catch (error) {
    toast.add({
      title: 'Could not start tournament',
      description: error instanceof Error ? error.message : 'Tournament start failed.',
      color: 'error'
    })
  } finally {
    isMutating.value = false
  }
}

async function playAssignedMatch() {
  if (!userStore.getToken || assignedMatchId.value === null) {
    return
  }

  isLaunchingMatch.value = true
  try {
    const payload = await apiCreateTournamentMatchRoom(assignedMatchId.value, userStore.getToken)
    await router.push(`/game?room=${encodeURIComponent(payload.room_code)}`)
  } catch (error) {
    toast.add({
      title: 'Could not open match room',
      description: error instanceof Error ? error.message : 'Could not open the assigned tournament match.',
      color: 'error'
    })
  } finally {
    isLaunchingMatch.value = false
  }
}

onMounted(() => {
  void (async () => {
    await userStore.setTokenRetrieveProfile()
    await loadTournament()
  })()
})

watch(tournamentId, () => {
  void loadTournament()
})
</script>

<style scoped>
.tournament-detail-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #06060b 0%, #0a0a12 100%);
  padding: 32px 16px 48px;
}

.tournament-detail-shell {
  width: min(1180px, 100%);
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.detail-header-card,
.overview-card,
.content-card,
.state-card {
  padding: 22px;
  border: 1px solid #1a1a2e;
  border-radius: 16px;
  background: rgba(12, 12, 20, 0.92);
  color: #f4f4ff;
}

.detail-header-card {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
}

.page-eyebrow,
.meta-label {
  margin: 0;
  color: #6e6ea0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
}

.detail-header-card h1,
.section-header h2 {
  margin: 8px 0;
}

.page-copy,
.state-copy,
.hint-copy,
.winner-copy,
.personal-copy {
  margin: 0;
  color: #9b9bc7;
  line-height: 1.5;
}

.nav-link,
.action-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10px 14px;
  border: 1px solid #2e2e56;
  border-radius: 10px;
  background: #1d1d38;
  color: #f0f0ff;
  font-family: monospace;
  font-size: 13px;
  text-decoration: none;
  cursor: pointer;
}

.nav-link:hover,
.action-button:hover {
  background: #26264a;
}

.action-button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.action-button-secondary {
  background: transparent;
}

.state-card-error {
  border-color: #4a1f2c;
}

.state-title {
  margin: 0 0 8px;
  font-size: 20px;
}

.detail-overview {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(300px, 0.8fr);
  gap: 16px;
}

.overview-card {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.overview-card-primary {
  gap: 18px;
}

.overview-topline {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.overview-subtle,
.section-meta,
.entry-meta,
.entry-match,
.match-status {
  color: #8f8fb5;
  font-size: 13px;
}

.overview-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.overview-item,
.entry-card,
.match-card {
  border: 1px solid #1a1a2e;
  border-radius: 12px;
  background: rgba(8, 8, 14, 0.85);
}

.overview-item {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 6px;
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
  border-color: #2d5d4f;
  color: #8ee4bf;
}

.status-in_progress {
  border-color: #66551f;
  color: #ffd166;
}

.status-finished {
  border-color: #4d3f69;
  color: #cdb4ff;
}

.card-title {
  margin: 0;
  font-size: 18px;
}

.card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
}

.empty-inline {
  color: #8f8fb5;
}

.entries-list {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 12px;
}

.entry-card {
  padding: 14px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}

.entry-name {
  margin: 0 0 4px;
}

.entry-side {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;
}

.entry-seed {
  color: #ffd166;
  font-size: 13px;
}

.bracket-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 16px;
}

.round-column {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.round-header {
  color: #c8c8e8;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
}

.match-card {
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.match-headline {
  display: flex;
  justify-content: space-between;
  gap: 12px;
}

.participant-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.participant-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  border-radius: 10px;
  background: rgba(14, 14, 24, 0.92);
}

.participant-row-empty {
  color: #5f5f80;
}

.participant-row-winner {
  border: 1px solid #66551f;
  color: #ffe29a;
}

.participant-name {
  font-weight: 600;
}

.participant-score {
  color: inherit;
}

@media (max-width: 900px) {
  .detail-overview {
    grid-template-columns: 1fr;
  }
}

@media (max-width: 768px) {
  .detail-header-card,
  .section-header,
  .overview-topline,
  .entry-card,
  .match-headline {
    flex-direction: column;
    align-items: flex-start;
  }

  .overview-grid,
  .entries-list,
  .bracket-grid {
    grid-template-columns: 1fr;
  }

  .entry-side {
    align-items: flex-start;
  }
}
</style>
