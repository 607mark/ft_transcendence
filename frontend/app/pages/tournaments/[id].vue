<template>
  <div class="tournament-detail-page" :class="{ 'tournament-detail-page-dark': isDark }">
    <UPageHero
      :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
      :title="heroTitle"
      description="Follow the bracket, register, and play your matches."
    >
      <template #top>
        <HeroBackground />
      </template>
    </UPageHero>

    <UContainer class="py-8 sm:py-10">
      <div class="mb-6">
        <UButton
          icon="i-lucide-arrow-left"
          :label="tournamentBackLabel"
          color="neutral"
          variant="ghost"
          :to="tournamentBackDest"
        />
      </div>

      <div class="flex flex-col gap-5">
        <div v-if="errorMessage" class="state-card state-card-error">
          <p class="state-title">Could not load tournament</p>
          <p class="state-copy">{{ errorMessage }}</p>
          <button class="action-button" type="button" @click="loadTournament">Try again</button>
        </div>

        <div v-else-if="isLoading" class="state-card">
          <p class="state-title">Loading bracket…</p>
          <p class="state-copy">Fetching tournament details.</p>
        </div>

        <template v-else-if="tournament">
          <!-- Zone 1: Status bar -->
          <div class="status-bar">
            <span class="status-pill" :class="statusClass(tournament.status)">
              {{ statusLabel(tournament.status) }}
            </span>
            <span class="status-meta">{{ tournament.registered_count }} / {{ tournament.max_players }} players</span>
            <span v-if="tournament.started_at" class="status-meta status-meta-sep">
              Started {{ formatDate(tournament.started_at) }}
            </span>
            <span v-if="tournament.ended_at" class="status-meta status-meta-sep">
              Ended {{ formatDate(tournament.ended_at) }}
            </span>
          </div>

          <!-- Zone 2: Winner banner -->
          <div v-if="winnerEntry" class="winner-banner">
            <span class="winner-star" aria-hidden="true">★</span>
            <span class="winner-label">Winner</span>
            <NuxtLink
              :to="`/users/${winnerEntry.user.id}?back=/tournaments/${tournament.id}`"
              class="winner-name hover:underline"
            >{{ winnerEntry.user.username }}</NuxtLink>
          </div>

          <!-- Zone 3: Action zone -->
          <div v-if="shouldShowActionZone" class="action-zone">
            <!-- Play assigned match (highest priority) -->
            <button
              v-if="assignedMatchId !== null && isAssignedMatchReady"
              class="action-button action-button-play"
              type="button"
              :disabled="isLaunchingMatch || isMutating"
              @click="playAssignedMatch"
            >
              {{ isLaunchingMatch ? 'Opening match…' : 'Play your match' }}
            </button>

            <!-- Staff: start tournament -->
            <button
              v-if="isStaff && tournament.status === 'open'"
              class="action-button"
              type="button"
              :disabled="!tournament.can_start || isMutating || isLaunchingMatch"
              @click="startTournament"
            >
              {{ isMutating ? 'Starting…' : 'Start tournament' }}
            </button>

            <!-- Registration -->
            <button
              v-if="isLoggedIn && tournament.status === 'open' && tournament.is_registered"
              class="action-button action-button-secondary"
              type="button"
              :disabled="isMutating || isLaunchingMatch"
              @click="unregister"
            >
              {{ isMutating ? 'Leaving…' : 'Leave tournament' }}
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

            <!-- Contextual messages -->
            <p v-if="!isLoggedIn && tournament.status === 'open'" class="hint-copy">
              Log in to register for this tournament.
            </p>
            <p v-if="tournament.status === 'open' && tournament.is_registered && !isMutating" class="hint-copy hint-registered">
              You are registered and waiting for the tournament to start.
            </p>
            <p v-if="myEntry?.status === 'queued' && tournament.status === 'in_progress'" class="hint-copy">
              Waiting for your match to be assigned…
            </p>
            <p v-if="myEntry?.status === 'assigned' && !isAssignedMatchReady && tournament.status === 'in_progress'" class="hint-copy">
              Waiting for your opponent to be assigned…
            </p>
            <p v-if="myEntry?.status === 'eliminated'" class="hint-copy hint-eliminated">
              You have been eliminated.
            </p>
          </div>

          <!-- Zone 4: Bracket -->
          <section class="content-card">
            <div class="section-header">
              <h2 class="section-title">Bracket</h2>
              <span v-if="tournament.bracket.length > 0" class="section-meta">
                {{ tournament.bracket.length }} {{ tournament.bracket.length === 1 ? 'round' : 'rounds' }}
              </span>
            </div>
            <div v-if="tournament.bracket.length === 0" class="empty-inline">
              The bracket will appear once the tournament starts.
            </div>
            <div v-else class="bracket-outer">
              <div class="bracket-inner">
                <div
                  v-for="rd in bracketRounds"
                  :key="rd.round"
                  class="round-col"
                >
                  <div class="round-label">{{ rd.label }}</div>
                  <div class="round-matches">
                    <div
                      v-for="(group, gIdx) in rd.pairGroups"
                      :key="gIdx"
                      class="pair-group"
                    >
                      <div
                        v-for="match in group.matches"
                        :key="match.id"
                        class="match-slot"
                      >
                        <div
                          class="match-card"
                          :class="{ 'match-card-done': match.winner_participant_id !== null }"
                        >
                          <div
                            v-for="slot in normalizedParticipants(match.participants)"
                            :key="slot.key"
                            class="participant-row"
                            :class="{
                              'participant-row-winner': slot.participant?.result === 'win',
                              'participant-row-eliminated': slot.participant?.result === 'loss',
                            }"
                          >
                            <NuxtLink
                              v-if="slot.participant"
                              :to="`/users/${slot.participant.user_id}?back=/tournaments/${tournament.id}`"
                              class="participant-name hover:underline"
                            >{{ slot.participant.username }}</NuxtLink>
                            <span v-else class="participant-name participant-tbd">TBD</span>
                            <span
                              v-if="match.winner_participant_id !== null && slot.participant"
                              class="participant-score"
                            >{{ slot.participant.score }}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </section>

        </template>
      </div>
    </UContainer>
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
  type TournamentBracketMatch,
  type TournamentBracketParticipant,
  type TournamentDetail,
  type TournamentSummary,
} from '@/services/tournaments'
import { useUserStore } from '@/stores/user'

const route = useRoute()
const router = useRouter()
const toast = useAppToast()
const userStore = useUserStore()
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')

const tournament = ref<TournamentDetail | null>(null)
const isLoading = ref(true)
const isMutating = ref(false)
const isLaunchingMatch = ref(false)
const errorMessage = ref<string | null>(null)

const tournamentId = computed(() => Number(route.params.id))
const isLoggedIn = computed(() => userStore.isLoggedIn)
const authToken = computed(() => (isLoggedIn.value ? userStore.getToken : ''))
const isStaff = computed(() => Boolean(userStore.getUser.is_staff))
const heroTitle = computed(() => tournament.value?.name ?? 'Tournament')

const SAFE_BACK_RE = /^\/game(\?.*)?$/
const tournamentBackDest = computed(() => {
  const back = route.query.back
  if (typeof back === 'string' && SAFE_BACK_RE.test(back)) return back
  return '/tournaments'
})
const tournamentBackLabel = computed(() =>
  SAFE_BACK_RE.test(String(route.query.back ?? '')) ? 'Game lobby' : 'Tournaments'
)

function statusLabel(status: TournamentSummary['status']) {
  switch (status) {
    case 'open': return 'Open'
    case 'in_progress': return 'In progress'
    case 'finished': return 'Finished'
  }
}

function statusClass(status: TournamentSummary['status']) {
  return `status-${status}`
}


function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString('en', { month: 'short', day: 'numeric', year: 'numeric' })
}

function normalizedParticipants(participants: TournamentBracketParticipant[]) {
  const byTeam = new Map(participants.map((p) => [p.team, p]))
  return [1, 2].map((team) => ({
    key: `${team}-${byTeam.get(team)?.participant_id ?? 'empty'}`,
    participant: byTeam.get(team) ?? null,
  }))
}

const myEntry = computed(() => {
  if (!tournament.value || userStore.getUser.id === -1) return null
  return tournament.value.entries.find((e) => e.user.id === userStore.getUser.id) ?? null
})

const assignedMatchId = computed(() => {
  if (!myEntry.value || tournament.value?.status !== 'in_progress') return null
  if (myEntry.value.status !== 'assigned' || myEntry.value.match_id === null) return null
  return myEntry.value.match_id
})

const assignedMatch = computed(() => {
  if (!tournament.value || assignedMatchId.value === null) return null
  for (const round of tournament.value.bracket) {
    const match = round.matches.find((item) => item.id === assignedMatchId.value)
    if (match) return match
  }
  return null
})

const isAssignedMatchReady = computed(() => {
  if (assignedMatch.value === null) return false
  const teams = new Set(assignedMatch.value.participants.map((participant) => participant.team))
  return assignedMatch.value.participants.length === 2 && teams.has(1) && teams.has(2)
})

const shouldShowActionZone = computed(() => {
  if (!tournament.value) return false

  return (
    (assignedMatchId.value !== null && isAssignedMatchReady.value) ||
    (isStaff.value && tournament.value.status === 'open') ||
    (isLoggedIn.value && tournament.value.status === 'open' && tournament.value.is_registered) ||
    (tournament.value.status === 'open' && !tournament.value.is_registered) ||
    (!isLoggedIn.value && tournament.value.status === 'open') ||
    (myEntry.value?.status === 'assigned' && tournament.value.status === 'in_progress') ||
    (myEntry.value?.status === 'queued' && tournament.value.status === 'in_progress') ||
    myEntry.value?.status === 'eliminated'
  )
})

const winnerEntry = computed(() => {
  if (!tournament.value || tournament.value.winner_entry_id === null) return null
  return tournament.value.entries.find((e) => e.id === tournament.value?.winner_entry_id) ?? null
})

// ─── Bracket ───────────────────────────────────────────────────────────────────

function roundLabel(idx: number, total: number): string {
  const fromEnd = total - 1 - idx
  if (fromEnd === 0) return 'Final'
  if (fromEnd === 1 && total > 1) return 'Semifinals'
  if (fromEnd === 2 && total > 2) return 'Quarterfinals'
  return `Round ${idx + 1}`
}

const bracketRounds = computed(() => {
  const rounds = tournament.value?.bracket ?? []
  const total = rounds.length
  return rounds.map((r, idx) => {
    const pairGroups: { matches: TournamentBracketMatch[] }[] = []
    for (let i = 0; i < r.matches.length; i += 2) {
      pairGroups.push({ matches: r.matches.slice(i, i + 2) })
    }
    return { round: r.round, label: roundLabel(idx, total), pairGroups }
  })
})

// ─── Actions ──────────────────────────────────────────────────────────────────

async function loadTournament() {
  if (!Number.isFinite(tournamentId.value)) {
    errorMessage.value = 'Tournament id is invalid.'
    isLoading.value = false
    return
  }
  isLoading.value = true
  errorMessage.value = null
  try {
    tournament.value = await apiGetTournament(tournamentId.value, authToken.value || undefined)
  } catch (error) {
    errorMessage.value = error instanceof Error ? error.message : 'Could not load tournament.'
  } finally {
    isLoading.value = false
  }
}

async function register() {
  if (!authToken.value) {
    toast.add({ title: 'Login required', description: 'You need to log in before registering for tournaments.', color: 'warning', duration: 5000 })
    return
  }
  isMutating.value = true
  try {
    await apiRegisterTournament(tournamentId.value, authToken.value)
    toast.add({ title: 'Registered', description: 'You are now registered for the tournament.', color: 'success', duration: 4000 })
    await loadTournament()
  } catch (error) {
    toast.add({ title: 'Registration failed', description: error instanceof Error ? error.message : 'Could not register for the tournament.', color: 'error', duration: 6000 })
  } finally {
    isMutating.value = false
  }
}

async function unregister() {
  if (!authToken.value) return
  isMutating.value = true
  try {
    await apiUnregisterTournament(tournamentId.value, authToken.value)
    toast.add({ title: 'Registration removed', description: 'You are no longer registered for the tournament.', color: 'success', duration: 4000 })
    await loadTournament()
  } catch (error) {
    toast.add({ title: 'Could not leave tournament', description: error instanceof Error ? error.message : 'Could not leave the tournament.', color: 'error', duration: 6000 })
  } finally {
    isMutating.value = false
  }
}

async function startTournament() {
  if (!authToken.value || !isStaff.value) return
  isMutating.value = true
  try {
    tournament.value = await apiStartTournament(tournamentId.value, authToken.value)
    toast.add({ title: 'Tournament started', description: 'Bracket generated and matches assigned.', color: 'success', duration: 4000 })
  } catch (error) {
    toast.add({ title: 'Could not start tournament', description: error instanceof Error ? error.message : 'Tournament start failed.', color: 'error', duration: 6000 })
  } finally {
    isMutating.value = false
  }
}

async function playAssignedMatch() {
  if (!authToken.value || assignedMatchId.value === null) return
  isLaunchingMatch.value = true
  try {
    const payload = await apiCreateTournamentMatchRoom(assignedMatchId.value, authToken.value)
    await router.push(`/game?room=${encodeURIComponent(payload.room_code)}`)
  } catch (error) {
    toast.add({ title: 'Could not open match room', description: error instanceof Error ? error.message : 'Could not open the assigned tournament match.', color: 'error', duration: 6000 })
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
  --surface-border: #d8deec;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --heading: #182130;
  --text-muted: #5e6b82;
  --text-subtle: #7f8aa3;
  --control-border: #ccd6e4;
  --control-bg: #eef2ff;
  --control-hover: #e2e8ff;
  --control-text: #243041;
  --status-open: #1f7a52;
  --status-progress: #9a6700;
  --status-finished: #6a4fb0;
  --state-error-border: color-mix(in srgb, #b42318 35%, var(--surface-border));
  --connector-color: #c8cfe0;
  --winner-bg: color-mix(in srgb, #d4af37 12%, var(--surface-bg));
  --winner-border: color-mix(in srgb, #d4af37 35%, var(--surface-border));
  --winner-text: #7a5c00;
  --action-zone-bg: var(--surface-bg-soft);
}

.tournament-detail-page-dark {
  --surface-border: #1a1a2e;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.85);
  --heading: #f4f4ff;
  --text-muted: #9b9bc7;
  --text-subtle: #8f8fb5;
  --control-border: #2e2e56;
  --control-bg: #1d1d38;
  --control-hover: #26264a;
  --control-text: #f0f0ff;
  --status-open: #8ee4bf;
  --status-progress: #ffd166;
  --status-finished: #cdb4ff;
  --state-error-border: color-mix(in srgb, #8d3c4d 42%, var(--surface-border));
  --connector-color: #2e2e56;
  --winner-bg: color-mix(in srgb, #d4af37 10%, var(--surface-bg));
  --winner-border: color-mix(in srgb, #d4af37 28%, var(--surface-border));
  --winner-text: #ffd166;
  --action-zone-bg: var(--surface-bg-soft);
}

/* ── Typography helpers ────────────────────────────────────────────────────── */

.state-copy,
.hint-copy {
  margin: 0;
  color: var(--text-muted);
  line-height: 1.5;
  font-size: 14px;
}

.hint-registered {
  color: var(--status-open);
}

.hint-eliminated {
  color: var(--text-subtle);
}

/* ── Buttons ───────────────────────────────────────────────────────────────── */

.action-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10px 18px;
  border: 1px solid var(--control-border);
  border-radius: 10px;
  background: var(--control-bg);
  color: var(--control-text);
  font-family: monospace;
  font-size: 13px;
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

.action-button-play {
  font-weight: 700;
  background: var(--control-bg);
  border-color: var(--status-open);
  color: var(--status-open);
}

.action-button-play:hover {
  background: color-mix(in srgb, var(--status-open) 12%, var(--control-bg));
}

/* ── State cards ───────────────────────────────────────────────────────────── */

.state-card,
.content-card {
  padding: 22px;
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  background: var(--surface-bg);
  color: var(--heading);
}

.state-card-error {
  border-color: var(--state-error-border);
}

.state-title {
  margin: 0 0 8px;
  font-size: 20px;
}

/* ── Zone 1: Status bar ────────────────────────────────────────────────────── */

.status-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.status-meta {
  font-size: 13px;
  color: var(--text-subtle);
}

.status-meta-sep::before {
  content: '·';
  margin-right: 10px;
  color: var(--text-subtle);
}

.status-pill {
  display: inline-flex;
  align-items: center;
  padding: 5px 10px;
  border-radius: 999px;
  border: 1px solid;
  font-size: 11px;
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

/* ── Zone 2: Winner banner ─────────────────────────────────────────────────── */

.winner-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 16px 22px;
  border: 1px solid var(--winner-border);
  border-radius: 16px;
  background: var(--winner-bg);
}

.winner-star {
  font-size: 22px;
  color: var(--winner-text);
  line-height: 1;
}

.winner-label {
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--winner-text);
  opacity: 0.75;
}

.winner-name {
  font-size: 18px;
  font-weight: 700;
  color: var(--winner-text);
}

/* ── Zone 3: Action zone ───────────────────────────────────────────────────── */

.action-zone {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  padding: 18px 22px;
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  background: var(--action-zone-bg);
}

/* ── Zone 4: Bracket ───────────────────────────────────────────────────────── */

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 20px;
}

.section-title {
  margin: 0;
  font-size: 18px;
  color: var(--heading);
}

.section-meta {
  font-size: 13px;
  color: var(--text-subtle);
}

.empty-inline {
  color: var(--text-muted);
  font-size: 14px;
}

.bracket-outer {
  overflow-x: auto;
  padding-bottom: 8px;
}

.bracket-inner {
  display: flex;
  align-items: stretch;
  min-width: max-content;
}

.round-col {
  display: flex;
  flex-direction: column;
  margin-right: 48px;
  width: 192px;
  flex-shrink: 0;
}

.round-col:last-child {
  margin-right: 0;
}

.round-label {
  text-align: center;
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--text-subtle);
  margin-bottom: 12px;
  flex-shrink: 0;
}

.round-matches {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.pair-group {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
}

/* Vertical connector bar (right side of pair-group, not last round) */
.round-col:not(:last-child) .pair-group::after {
  content: '';
  position: absolute;
  right: -24px;
  top: 25%;
  height: 50%;
  width: 1px;
  background: var(--connector-color);
}

.match-slot {
  flex: 1;
  display: flex;
  align-items: center;
  padding: 5px 0;
  position: relative;
}

/* Right arm (not last round) */
.round-col:not(:last-child) .match-slot::after {
  content: '';
  position: absolute;
  left: 100%;
  top: 50%;
  width: 24px;
  height: 1px;
  background: var(--connector-color);
}

/* Left arm (not first round) */
.round-col:not(:first-child) .match-slot::before {
  content: '';
  position: absolute;
  right: 100%;
  top: 50%;
  width: 24px;
  height: 1px;
  background: var(--connector-color);
}

.match-card {
  width: 100%;
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  background: var(--surface-bg-soft);
  overflow: hidden;
}

.match-card-done {
  border-color: color-mix(in srgb, var(--status-progress) 30%, var(--surface-border));
}

.participant-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 9px 12px;
  gap: 8px;
  border-bottom: 1px solid var(--surface-border);
}

.participant-row:last-child {
  border-bottom: none;
}

.participant-row-winner {
  background: color-mix(in srgb, var(--status-progress) 10%, transparent);
  color: var(--status-progress);
}

.participant-row-eliminated {
  opacity: 0.45;
}

.participant-name {
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  min-width: 0;
  flex: 1;
}

.participant-tbd {
  color: var(--text-subtle);
  font-weight: 400;
}

.participant-score {
  font-size: 13px;
  font-variant-numeric: tabular-nums;
  flex-shrink: 0;
}

/* ── Responsive ────────────────────────────────────────────────────────────── */

@media (max-width: 640px) {
  .status-bar {
    gap: 8px;
  }

  .round-col {
    width: 160px;
  }

  .action-zone {
    padding: 14px 16px;
  }

  .state-card,
  .content-card {
    padding: 16px;
  }
}
</style>
