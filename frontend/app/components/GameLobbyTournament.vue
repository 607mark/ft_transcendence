<template>
  <div class="subview-body">
    <div class="tournament-header">
      <p class="subview-title">Tournaments</p>
      <button
        class="refresh-btn"
        type="button"
        :disabled="isLoadingTournaments || isTournamentRefreshing"
        :title="isTournamentRefreshing ? 'Refreshing…' : 'Refresh'"
        @click="loadTournamentPanel(true)"
      >
        <UIcon name="i-lucide-refresh-cw" :class="{ spin: isTournamentRefreshing }" style="width:14px;height:14px" />
      </button>
    </div>

    <!-- not logged in -->
    <template v-if="!isLoggedIn">
      <p class="subview-tldr">Log in to view your registered and urgent tournament matches.</p>
      <div class="lobby-actions">
        <button class="lobby-button" type="button" @click="goToLogin">Log in</button>
        <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">Sign up</button>
      </div>
    </template>

    <template v-else-if="isLoadingTournaments">
      <p class="subview-tldr">Loading tournaments…</p>
    </template>

    <template v-else-if="tournamentLoadError">
      <p class="tournament-error">{{ tournamentLoadError }}</p>
      <button class="lobby-button" type="button" @click="loadTournamentPanel(false)">Try again</button>
    </template>

    <template v-else>
      <!-- Urgent -->
      <div class="tourney-section">
        <button class="tourney-section-toggle" type="button" @click="sectionOpen.urgent = !sectionOpen.urgent">
          <span class="tourney-section-label">
            Urgent — match ready
            <span v-if="urgentMatches.length" class="tourney-count tourney-count-urgent">{{ urgentMatches.length }}</span>
          </span>
          <UIcon :name="sectionOpen.urgent ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'" style="width:12px;height:12px;flex-shrink:0" />
        </button>
        <Transition
          :css="false"
          @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter"
          @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave"
        >
          <div v-if="sectionOpen.urgent" class="tourney-section-body">
            <p v-if="urgentMatches.length === 0" class="tourney-empty">No matches waiting for you.</p>
            <template v-else>
              <div v-for="item in urgentMatches" :key="item.matchId" class="tourney-row tourney-row-urgent">
                <div class="tourney-row-info">
                  <NuxtLink class="tourney-row-name tourney-name-link" :to="`/tournaments/${item.tournamentId}?back=/game?lobby=tournament`">{{ item.tournamentName }}</NuxtLink>
                  <span class="tourney-row-meta">Match #{{ item.matchId }}</span>
                </div>
                <div class="tourney-row-actions">
                  <button
                    class="lobby-button tourney-play-btn"
                    type="button"
                    :disabled="isLaunchingMatch !== null"
                    @click="playMatch(item.matchId)"
                  >
                    {{ isLaunchingMatch === item.matchId ? 'Opening…' : 'Play →' }}
                  </button>
                </div>
              </div>
            </template>
          </div>
        </Transition>
      </div>

      <!-- Registered -->
      <div class="tourney-section">
        <button class="tourney-section-toggle" type="button" @click="sectionOpen.registered = !sectionOpen.registered">
          <span class="tourney-section-label">
            Registered
            <span v-if="registeredTournaments.length" class="tourney-count">{{ registeredTournaments.length }}</span>
          </span>
          <UIcon :name="sectionOpen.registered ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'" style="width:12px;height:12px;flex-shrink:0" />
        </button>
        <Transition
          :css="false"
          @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter"
          @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave"
        >
          <div v-if="sectionOpen.registered" class="tourney-section-body">
            <p v-if="registeredTournaments.length === 0" class="tourney-empty">You're not registered in any tournament.</p>
            <template v-else>
              <div v-for="t in registeredTournaments" :key="t.id" class="tourney-row">
                <div class="tourney-row-info">
                  <NuxtLink class="tourney-row-name tourney-name-link" :to="`/tournaments/${t.id}?back=/game?lobby=tournament`">{{ t.name }}</NuxtLink>
                  <span class="tourney-row-meta">{{ t.status === 'open' ? 'Waiting to start' : 'In progress' }}</span>
                </div>
                <button
                  v-if="t.status === 'open'"
                  class="lobby-button tourney-play-btn tourney-btn-danger"
                  type="button"
                  :disabled="isUnregisteringId !== null"
                  @click="unregisterTournament(t.id)"
                >
                  {{ isUnregisteringId === t.id ? 'Leaving…' : 'Leave' }}
                </button>
              </div>
            </template>
          </div>
        </Transition>
      </div>

      <!-- Available -->
      <div class="tourney-section">
        <button class="tourney-section-toggle" type="button" @click="sectionOpen.available = !sectionOpen.available">
          <span class="tourney-section-label">
            Available to join
            <span v-if="availableTournaments.length" class="tourney-count">{{ availableTournaments.length }}</span>
          </span>
          <UIcon :name="sectionOpen.available ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'" style="width:12px;height:12px;flex-shrink:0" />
        </button>
        <Transition
          :css="false"
          @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter"
          @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave"
        >
          <div v-if="sectionOpen.available" class="tourney-section-body">
            <p v-if="availableTournaments.length === 0" class="tourney-empty">No open tournaments to join right now.</p>
            <template v-else>
              <div v-for="t in availableTournaments" :key="t.id" class="tourney-row">
                <div class="tourney-row-info">
                  <NuxtLink class="tourney-row-name tourney-name-link" :to="`/tournaments/${t.id}?back=/game?lobby=tournament`">{{ t.name }}</NuxtLink>
                  <span class="tourney-row-meta">{{ t.registered_count }} / {{ t.max_players }} players</span>
                </div>
                <button
                  class="lobby-button tourney-play-btn"
                  type="button"
                  :disabled="isJoiningId !== null"
                  @click="joinTournament(t.id)"
                >
                  {{ isJoiningId === t.id ? 'Joining…' : 'Join' }}
                </button>
              </div>
            </template>
          </div>
        </Transition>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import {
  apiListTournaments, apiGetTournament,
  apiCreateTournamentMatchRoom, apiRegisterTournament, apiUnregisterTournament,
  type TournamentSummary,
} from '@/services/tournaments'
import { useUserStore } from '@/stores/user'
import { useExpandAnimation } from '@/composables/useExpandAnimation'

const props = defineProps<{
  isLoggedIn: boolean
  authToken: string
}>()

const router = useRouter()
const toast = useAppToast()
const userStore = useUserStore()
const { beforeExpandEnter, onExpandEnter, afterExpandEnter, beforeExpandLeave, onExpandLeave, afterExpandLeave } = useExpandAnimation()

type UrgentMatch = { tournamentId: number; tournamentName: string; matchId: number }

const isLoadingTournaments = ref(false)
const isTournamentRefreshing = ref(false)
const tournamentLoadError = ref<string | null>(null)
const urgentMatches = ref<UrgentMatch[]>([])
const registeredTournaments = ref<TournamentSummary[]>([])
const availableTournaments = ref<TournamentSummary[]>([])
const sectionOpen = ref({ urgent: true, registered: true, available: true })
const isLaunchingMatch = ref<number | null>(null)
const isJoiningId = ref<number | null>(null)
const isUnregisteringId = ref<number | null>(null)

async function loadTournamentPanel(silent = false) {
  if (silent) isTournamentRefreshing.value = true
  else isLoadingTournaments.value = true
  tournamentLoadError.value = null

  try {
    const token = props.authToken || undefined
    const list = await apiListTournaments(token)
    const needDetail = list.filter(t => t.is_registered && t.status === 'in_progress')
    const detailMap = new Map<number, Awaited<ReturnType<typeof apiGetTournament>> | null>()
    await Promise.all(
      needDetail.map(async (t) => {
        try { detailMap.set(t.id, await apiGetTournament(t.id, token)) }
        catch { detailMap.set(t.id, null) }
      })
    )

    const myId = userStore.getUser?.id
    const newUrgent: UrgentMatch[] = []
    const newRegistered: TournamentSummary[] = []

    for (const t of list) {
      if (!t.is_registered || t.status === 'finished') continue
      if (t.status === 'in_progress') {
        const detail = detailMap.get(t.id)
        const myEntry = myId != null ? detail?.entries.find(e => e.user.id === myId) : undefined
        let assignedMatch = null
        if (myEntry?.match_id != null) {
          assignedMatch = detail?.bracket.flatMap(r => r.matches).find(m => m.id === myEntry.match_id) ?? null
        }
        const matchReady = assignedMatch != null
          && assignedMatch.participants.length === 2
          && new Set(assignedMatch.participants.map(p => p.team)).size === 2

        if (myEntry?.status === 'assigned' && myEntry.match_id !== null && matchReady) {
          newUrgent.push({ tournamentId: t.id, tournamentName: t.name, matchId: myEntry.match_id })
        } else {
          newRegistered.push(t)
        }
      } else {
        newRegistered.push(t)
      }
    }

    urgentMatches.value = newUrgent
    registeredTournaments.value = newRegistered
    availableTournaments.value = list.filter(t => !t.is_registered && t.can_register && t.status === 'open')
  } catch (err) {
    tournamentLoadError.value = err instanceof Error ? err.message : 'Could not load tournaments.'
  } finally {
    isLoadingTournaments.value = false
    isTournamentRefreshing.value = false
  }
}

async function unregisterTournament(id: number) {
  if (!props.authToken) return
  isUnregisteringId.value = id
  try {
    await apiUnregisterTournament(id, props.authToken)
    toast.add({ title: 'Unregistered', description: 'You have left the tournament.', color: 'success', duration: 3000 })
    await loadTournamentPanel(true)
  } catch (err) {
    toast.add({ title: 'Could not unregister', description: err instanceof Error ? err.message : 'Try again.', color: 'error', duration: 5000 })
  } finally {
    isUnregisteringId.value = null
  }
}

async function joinTournament(id: number) {
  if (!props.authToken) return
  isJoiningId.value = id
  try {
    await apiRegisterTournament(id, props.authToken)
    toast.add({ title: 'Registered', description: 'You have joined the tournament.', color: 'success', duration: 3000 })
    await loadTournamentPanel(true)
  } catch (err) {
    toast.add({ title: 'Could not join tournament', description: err instanceof Error ? err.message : 'Try again.', color: 'error', duration: 5000 })
  } finally {
    isJoiningId.value = null
  }
}

async function playMatch(matchId: number) {
  if (!props.authToken) return
  isLaunchingMatch.value = matchId
  try {
    const payload = await apiCreateTournamentMatchRoom(matchId, props.authToken)
    await router.push({ path: '/game', query: { room: payload.room_code } })
  } catch (err) {
    toast.add({ title: 'Could not open match room', description: err instanceof Error ? err.message : 'Try again.', color: 'error', duration: 5000 })
    isLaunchingMatch.value = null
  }
}

function goToLogin() { router.push({ path: '/login', query: { redirect: '/game?lobby=tournament' } }) }
function goToSignup() { router.push({ path: '/signup', query: { redirect: '/game?lobby=tournament' } }) }

onMounted(() => {
  if (props.isLoggedIn) void loadTournamentPanel(false)
})
</script>

<style scoped>
.subview-body { display: flex; flex-direction: column; gap: 14px; }
.subview-title { margin: 0; font-size: 20px; color: var(--text-heading); }
.subview-tldr  { margin: 0; color: var(--text-body); font-size: 13px; line-height: 1.7; }

.tournament-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.tournament-header .subview-title { margin: 0; }

.refresh-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px; height: 28px;
  padding: 0;
  border: 1px solid var(--surface-border);
  border-radius: 6px;
  background: transparent;
  color: var(--text-subtle);
  cursor: pointer;
  flex-shrink: 0;
  transition: background 0.1s ease, color 0.1s ease;
}

.refresh-btn:hover    { background: var(--button-hover); color: var(--text-heading); }
.refresh-btn:disabled { opacity: 0.45; cursor: not-allowed; }

@keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
.spin { animation: spin 0.7s linear infinite; }

.tournament-error { margin: 0; color: var(--error-text); font-size: 13px; }

.tourney-section { border: 1px solid var(--surface-border); border-radius: 10px; overflow: hidden; }

.tourney-section-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 10px 14px;
  border: none;
  background: var(--surface-bg-soft);
  color: var(--text-body);
  font-family: monospace;
  font-size: 13px;
  cursor: pointer;
  text-align: left;
}

.tourney-section-toggle:hover { background: var(--button-hover); }

.tourney-section-label { display: flex; align-items: center; gap: 7px; min-width: 0; }

.tourney-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  padding: 0 5px;
  height: 18px;
  border-radius: 999px;
  border: 1px solid var(--surface-border);
  background: var(--surface-bg);
  color: var(--text-subtle);
  font-size: 11px;
  line-height: 1;
  flex-shrink: 0;
}

.tourney-count-urgent { border-color: var(--danger-border); background: var(--danger-bg); color: var(--danger-text); }

.tourney-section-body {
  display: flex;
  flex-direction: column;
  border-top: 1px solid var(--surface-border);
  background: var(--surface-bg);
  max-height: 220px;
  overflow-y: auto;
}

.tourney-empty { margin: 0; padding: 12px 14px; color: var(--text-subtle); font-size: 12px; font-style: italic; }

.tourney-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--surface-border);
}

.tourney-row:last-child { border-bottom: none; }
.tourney-row-urgent { background: var(--danger-bg); }

.tourney-row-info { display: flex; flex-direction: column; gap: 2px; min-width: 0; }

.tourney-row-name {
  color: var(--text-heading);
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tourney-name-link { text-decoration: none; }
.tourney-name-link:hover { text-decoration: underline; color: var(--text-link); }

.tourney-row-meta { color: var(--text-subtle); font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em; }
.tourney-row-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

.lobby-button {
  position: relative;
  overflow: hidden;
  padding: 10px 14px;
  border: 1px solid var(--button-border);
  border-radius: 8px;
  background: var(--button-bg);
  color: var(--button-text);
  font-family: monospace;
  font-size: 13px;
  cursor: pointer;
}

.lobby-button:hover    { background: var(--button-hover); }
.lobby-button:disabled { cursor: not-allowed; opacity: 0.45; }
.lobby-button-secondary { background: transparent; }

.lobby-actions { display: flex; flex-wrap: wrap; gap: 10px; }

.tourney-play-btn { padding: 5px 12px; font-size: 12px; }
.tourney-btn-danger { border-color: var(--danger-border); background: var(--danger-bg); color: var(--danger-text); }
.tourney-btn-danger:hover:not(:disabled) { background: var(--danger-bg-hover); }
</style>
