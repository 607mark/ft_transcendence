<template>
  <div class="leaderboard-page" :class="{ 'leaderboard-page-dark': isDark }">
    <UPageHero
      :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
      title="Leaderboard"
      description="Top players ranked by match performance, plus your match history and achievements."
    >
      <template #top>
        <HeroBackground />
      </template>
    </UPageHero>

    <UContainer class="py-8 sm:py-10">
      <div class="mb-4">
        <UButton
          icon="i-lucide-arrow-left"
          label="Home"
          color="neutral"
          variant="ghost"
          to="/"
        />
      </div>

      <div class="flex flex-col gap-6">
      <div class="page-tabs">
        <button
          v-for="tab in sectionTabs"
          :key="tab.value"
          class="tab-button"
          :class="{ 'tab-button-active': activeSection === tab.value }"
          type="button"
          @click="activeSection = tab.value"
        >
          {{ tab.label }}
        </button>
      </div>

      <section v-if="activeSection === 'leaderboard'" class="content-card">
        <div class="section-header">
          <div>
            <h2>Leaderboard</h2>
            <p class="section-copy">
              Top 10 players by persisted results in the selected mode.
              <span v-if="isRefreshingLeaderboard" class="inline-status" aria-label="Updating leaderboard">
                <span class="inline-spinner" aria-hidden="true"></span>
              </span>
            </p>
          </div>
          <div class="tab-row" role="tablist" aria-label="Leaderboard mode">
            <button
              v-for="mode in statsModes"
              :key="`leaderboard-${mode.value}`"
              class="tab-button"
              :class="{ 'tab-button-active': leaderboardMode === mode.value }"
              type="button"
              @click="setLeaderboardMode(mode.value)"
            >
              {{ mode.label }}
            </button>
          </div>
        </div>

        <div v-if="leaderboardError" class="state-card state-card-error">
          <p class="state-title">Could not load leaderboard</p>
          <p class="state-copy">{{ leaderboardError }}</p>
          <button class="action-button" type="button" @click="loadLeaderboard">Try again</button>
        </div>

        <div v-else-if="isLoadingLeaderboard" class="state-card">
          <p class="state-title">Loading leaderboard…</p>
          <p class="state-copy">Fetching the latest rankings.</p>
        </div>

        <div v-else-if="leaderboard.length === 0" class="state-card">
          <p class="state-title">No ranked matches yet</p>
          <p class="state-copy">{{ leaderboardEmptyCopy }}</p>
        </div>

        <template v-else>
          <!-- Desktop grid table -->
          <div class="leaderboard-table">
            <div class="leaderboard-row leaderboard-row-head">
              <span>#</span>
              <span>Player</span>
              <span>Wins</span>
              <span>Losses</span>
              <span>Win rate</span>
            </div>
            <div v-for="(entry, index) in leaderboard" :key="entry.user_id" class="leaderboard-row">
              <span class="rank-cell">{{ index + 1 }}</span>
              <NuxtLink :to="`/users/${entry.user_id}?back=/leaderboard`" class="player-cell hover:underline">{{ entry.username }}</NuxtLink>
              <span>{{ entry.wins }}</span>
              <span>{{ entry.losses }}</span>
              <span>{{ formatWinRate(entry.win_rate) }}</span>
            </div>
          </div>

          <!-- Mobile cards -->
          <div class="lb-cards">
            <div v-for="(entry, index) in leaderboard" :key="`lbc-${entry.user_id}`" class="lb-card">
              <div class="lb-card-top">
                <span class="lb-rank">{{ index + 1 }}</span>
                <NuxtLink :to="`/users/${entry.user_id}?back=/leaderboard`" class="lb-username hover:underline">{{ entry.username }}</NuxtLink>
              </div>
              <div class="lb-card-stats">
                <div class="lb-stat">
                  <span class="meta-label">Wins</span>
                  <strong class="lb-stat-value">{{ entry.wins }}</strong>
                </div>
                <div class="lb-stat">
                  <span class="meta-label">Losses</span>
                  <strong class="lb-stat-value">{{ entry.losses }}</strong>
                </div>
                <div class="lb-stat">
                  <span class="meta-label">Win rate</span>
                  <strong class="lb-stat-value">{{ formatWinRate(entry.win_rate) }}</strong>
                </div>
              </div>
            </div>
          </div>
        </template>
      </section>

      <section v-else-if="activeSection === 'history'" class="content-card">
        <div class="section-header">
          <div>
            <h2>Match history</h2>
            <p class="section-copy">
              Your 10 most recent persisted matches in the selected mode.
              <span v-if="isRefreshingHistory" class="inline-status" aria-label="Updating match history">
                <span class="inline-spinner" aria-hidden="true"></span>
              </span>
            </p>
          </div>
          <div class="tab-row" role="tablist" aria-label="History mode">
            <button
              v-for="mode in statsModes"
              :key="`history-${mode.value}`"
              class="tab-button"
              :class="{ 'tab-button-active': historyMode === mode.value }"
              type="button"
              :disabled="!isLoggedIn"
              @click="setHistoryMode(mode.value)"
            >
              {{ mode.label }}
            </button>
          </div>
        </div>

        <div v-if="!isLoggedIn" class="state-card">
          <p class="state-title">Sign in to see your history</p>
          <p class="state-copy">
            Match history is private to your account. Log in or create an account to review your recent online and tournament matches.
          </p>
          <div class="card-actions">
            <NuxtLink class="action-button" :to="loginLink">Log in</NuxtLink>
            <NuxtLink class="action-button action-button-secondary" :to="signupLink">Sign up</NuxtLink>
          </div>
        </div>

        <div v-else-if="historyError" class="state-card state-card-error">
          <p class="state-title">Could not load history</p>
          <p class="state-copy">{{ historyError }}</p>
          <button class="action-button" type="button" @click="loadHistory">Try again</button>
        </div>

        <div v-else-if="isLoadingHistory" class="state-card">
          <p class="state-title">Loading history…</p>
          <p class="state-copy">Fetching your recent matches.</p>
        </div>

        <div v-else-if="history.length === 0" class="state-card">
          <p class="state-title">No matches in this tab</p>
          <p class="state-copy">{{ historyEmptyCopy }}</p>
        </div>

        <div v-else class="history-list">
          <article v-for="entry in history" :key="entry.match_id" class="history-card">
            <div class="history-card-top">
              <div>
                <p class="history-title">Match #{{ entry.match_id }}</p>
                <p class="history-date">{{ formatDate(entry.ended_at) }}</p>
              </div>
              <div class="history-pills">
                <span class="mode-pill" :class="`mode-pill-${entry.mode}`">{{ modeLabel(entry.mode) }}</span>
                <span class="result-pill" :class="resultClass(entry.result)">{{ resultLabel(entry.result) }}</span>
              </div>
            </div>

            <div class="history-grid">
              <div class="history-item">
                <span class="meta-label">Opponent</span>
                <NuxtLink v-if="entry.opponent" :to="`/users/${entry.opponent.user_id}?back=/leaderboard`" class="font-bold hover:underline">{{ entry.opponent.username }}</NuxtLink>
                <strong v-else>Unknown</strong>
              </div>
              <div class="history-item">
                <span class="meta-label">Score</span>
                <strong>{{ entry.my_score }} - {{ entry.opponent_score ?? '—' }}</strong>
              </div>
            </div>
          </article>
        </div>
      </section>

      <section v-else-if="activeSection === 'achievements'" class="content-card">
        <div class="section-header">
          <div>
            <h2>Achievements and progression</h2>
            <p class="section-copy">
              Track milestone wins and unlocked achievements from persisted online and tournament matches.
            </p>
          </div>
        </div>

        <div v-if="!isLoggedIn" class="state-card">
          <p class="state-title">Sign in to see your achievements</p>
          <p class="state-copy">
            Achievements and progression are tied to your account and only track persisted matches.
          </p>
          <div class="card-actions">
            <NuxtLink class="action-button" :to="loginLink">Log in</NuxtLink>
            <NuxtLink class="action-button action-button-secondary" :to="signupLink">Sign up</NuxtLink>
          </div>
        </div>

        <div v-else-if="summaryError" class="state-card state-card-error">
          <p class="state-title">Could not load achievements</p>
          <p class="state-copy">{{ summaryError }}</p>
          <button class="action-button" type="button" @click="loadSummary">Try again</button>
        </div>

        <div v-else-if="isLoadingSummary" class="state-card">
          <p class="state-title">Loading achievements…</p>
          <p class="state-copy">Fetching your progression and unlocked milestones.</p>
        </div>

        <div v-else-if="summary" class="achievements-layout">
          <article class="progress-card">
            <div class="progress-card-head">
              <div>
                <p class="meta-label">Progression</p>
                <h3 class="progress-title">{{ summary.wins }} total wins</h3>
              </div>
              <p class="progress-target">Next milestone: {{ summary.progress.target }} wins</p>
            </div>

            <div class="progress-track" aria-hidden="true">
              <div class="progress-fill" :style="{ width: `${progressPercent}%` }"></div>
            </div>

            <p class="progress-copy">
              {{ summary.progress.current }} / {{ summary.progress.target }} wins toward the next milestone.
            </p>

            <div class="progress-stats-grid">
              <div class="history-item">
                <span class="meta-label">Total matches</span>
                <strong>{{ summary.total_matches }}</strong>
              </div>
              <div class="history-item">
                <span class="meta-label">Online matches</span>
                <strong>{{ summary.online_matches }}</strong>
              </div>
              <div class="history-item">
                <span class="meta-label">Tournament matches</span>
                <strong>{{ summary.tournament_matches }}</strong>
              </div>
              <div class="history-item">
                <span class="meta-label">Losses</span>
                <strong>{{ summary.losses }}</strong>
              </div>
            </div>
          </article>

          <div class="achievement-grid">
            <article
              v-for="achievement in summary.achievements"
              :key="achievement.key"
              class="achievement-card"
              :class="{ 'achievement-card-unlocked': achievement.unlocked }"
            >
              <div class="achievement-card-top">
                <span class="achievement-badge" :class="{ 'achievement-badge-unlocked': achievement.unlocked }">
                  {{ achievement.unlocked ? 'Unlocked' : 'Locked' }}
                </span>
              </div>
              <h3 class="achievement-title">{{ achievement.label }}</h3>
              <p class="achievement-copy">{{ achievement.description }}</p>
            </article>
          </div>
        </div>
      </section>
      </div>
    </UContainer>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import {
  apiGetLeaderboard,
  apiGetMatchHistory,
  apiGetStatsSummary,
  type LeaderboardEntry,
  type MatchHistoryEntry,
  type StatsSummaryResponse,
  type StatsMode
} from '@/services/stats'
import { useUserStore } from '@/stores/user'

useSeoMeta({
  title: 'Leaderboard',
  description: 'Review the global leaderboard and your recent persisted Pong matches.'
})

const statsModes = [
  { label: 'All', value: 'all' as const },
  { label: 'Online', value: 'online' as const },
  { label: 'Tournament', value: 'tournament' as const }
]
const sectionTabs = [
  { label: 'Leaderboard', value: 'leaderboard' as const },
  { label: 'History', value: 'history' as const },
  { label: 'Achievements', value: 'achievements' as const }
]

const userStore = useUserStore()
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')
const activeSection = ref<(typeof sectionTabs)[number]['value']>('leaderboard')

const leaderboardMode = ref<StatsMode>('all')
const historyMode = ref<StatsMode>('all')

const leaderboard = ref<LeaderboardEntry[]>([])
const history = ref<MatchHistoryEntry[]>([])
const summary = ref<StatsSummaryResponse | null>(null)
const leaderboardCache = ref<Record<StatsMode, LeaderboardEntry[] | null>>({
  all: null,
  online: null,
  tournament: null
})
const historyCache = ref<Record<StatsMode, MatchHistoryEntry[] | null>>({
  all: null,
  online: null,
  tournament: null
})

const isLoadingLeaderboard = ref(true)
const isLoadingHistory = ref(false)
const isLoadingSummary = ref(false)
const isRefreshingLeaderboard = ref(false)
const isRefreshingHistory = ref(false)
const hasBootstrapped = ref(false)

const leaderboardError = ref<string | null>(null)
const historyError = ref<string | null>(null)
const summaryError = ref<string | null>(null)

const isLoggedIn = computed(() => userStore.isLoggedIn)
const authToken = computed(() => (isLoggedIn.value ? userStore.getToken : ''))
const loginLink = computed(() => `/login?redirect=${encodeURIComponent('/leaderboard')}`)
const signupLink = computed(() => `/signup?redirect=${encodeURIComponent('/leaderboard')}`)
const progressPercent = computed(() => {
  if (!summary.value || summary.value.progress.target <= 0) return 0
  return Math.max(0, Math.min(100, (summary.value.progress.current / summary.value.progress.target) * 100))
})

const leaderboardEmptyCopy = computed(() => {
  switch (leaderboardMode.value) {
    case 'online':
      return 'No persisted online matches have been completed yet.'
    case 'tournament':
      return 'No tournament matches have been completed yet.'
    default:
      return 'No persisted matches have been completed yet.'
  }
})

const historyEmptyCopy = computed(() => {
  switch (historyMode.value) {
    case 'online':
      return 'You have not completed any persisted online matches yet.'
    case 'tournament':
      return 'You have not completed any tournament matches yet.'
    default:
      return 'You have not completed any persisted matches yet.'
  }
})

function modeLabel(mode: Exclude<StatsMode, 'all'>) {
  return mode === 'tournament' ? 'Tournament' : 'Online'
}

function resultLabel(result: MatchHistoryEntry['result']) {
  switch (result) {
    case 'win':
      return 'Win'
    case 'loss':
      return 'Loss'
    case 'draw':
      return 'Draw'
    default:
      return 'Unknown'
  }
}

function resultClass(result: MatchHistoryEntry['result']) {
  if (result === 'win') return 'result-pill-win'
  if (result === 'loss') return 'result-pill-loss'
  return 'result-pill-draw'
}

function formatDate(value: string | null) {
  if (!value) return '—'
  return new Intl.DateTimeFormat(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  }).format(new Date(value))
}

function formatWinRate(value: number) {
  return `${Math.round(value * 100)}%`
}

async function loadLeaderboard(mode: StatsMode = leaderboardMode.value, options: { background?: boolean } = {}) {
  const background = options.background === true
  if (background) {
    isRefreshingLeaderboard.value = true
  } else {
    isLoadingLeaderboard.value = true
    isRefreshingLeaderboard.value = false
  }
  if (leaderboardMode.value === mode) {
    leaderboardError.value = null
  }
  try {
    const response = await apiGetLeaderboard(mode, 10)
    leaderboardCache.value[mode] = response.results
    if (leaderboardMode.value === mode) {
      leaderboard.value = response.results
    }
  } catch (error) {
    if (leaderboardMode.value === mode) {
      leaderboardError.value = error instanceof Error ? error.message : 'Could not load leaderboard.'
    }
  } finally {
    if (leaderboardMode.value === mode) {
      if (background) {
        isRefreshingLeaderboard.value = false
      } else {
        isLoadingLeaderboard.value = false
      }
    }
  }
}

async function loadHistory(mode: StatsMode = historyMode.value, options: { background?: boolean } = {}) {
  if (!authToken.value) {
    history.value = []
    historyError.value = null
    isLoadingHistory.value = false
    isRefreshingHistory.value = false
    return
  }

  const background = options.background === true
  if (background) {
    isRefreshingHistory.value = true
  } else {
    isLoadingHistory.value = true
    isRefreshingHistory.value = false
  }
  if (historyMode.value === mode) {
    historyError.value = null
  }
  try {
    const response = await apiGetMatchHistory(mode, 10, authToken.value)
    historyCache.value[mode] = response.results
    if (historyMode.value === mode) {
      history.value = response.results
    }
  } catch (error) {
    if (historyMode.value === mode) {
      historyError.value = error instanceof Error ? error.message : 'Could not load match history.'
    }
  } finally {
    if (historyMode.value === mode) {
      if (background) {
        isRefreshingHistory.value = false
      } else {
        isLoadingHistory.value = false
      }
    }
  }
}

async function loadSummary() {
  if (!authToken.value) {
    summary.value = null
    summaryError.value = null
    isLoadingSummary.value = false
    return
  }

  isLoadingSummary.value = true
  summaryError.value = null
  try {
    summary.value = await apiGetStatsSummary(authToken.value)
  } catch (error) {
    summaryError.value = error instanceof Error ? error.message : 'Could not load achievements and progression.'
  } finally {
    isLoadingSummary.value = false
  }
}

function setLeaderboardMode(mode: StatsMode) {
  if (leaderboardMode.value === mode) return
  leaderboardMode.value = mode
  leaderboardError.value = null
  isRefreshingLeaderboard.value = false
  const cached = leaderboardCache.value[mode]
  if (cached !== null) {
    leaderboard.value = cached
    isLoadingLeaderboard.value = false
    void loadLeaderboard(mode, { background: true })
    return
  }
  void loadLeaderboard(mode)
}

function setHistoryMode(mode: StatsMode) {
  if (historyMode.value === mode || !isLoggedIn.value) return
  historyMode.value = mode
  historyError.value = null
  isRefreshingHistory.value = false
  const cached = historyCache.value[mode]
  if (cached !== null) {
    history.value = cached
    isLoadingHistory.value = false
    void loadHistory(mode, { background: true })
    return
  }
  void loadHistory(mode)
}

watch(
  () => userStore.getToken,
  (nextToken, previousToken) => {
    if (!hasBootstrapped.value || nextToken === previousToken) return
    if (nextToken && nextToken !== previousToken) {
      historyCache.value = { all: null, online: null, tournament: null }
      void loadHistory()
      void loadSummary()
      return
    }
    if (!nextToken) {
      history.value = []
      historyError.value = null
      isLoadingHistory.value = false
      isRefreshingHistory.value = false
      historyCache.value = { all: null, online: null, tournament: null }
      summary.value = null
      summaryError.value = null
      isLoadingSummary.value = false
    }
  }
)

onMounted(() => {
  void (async () => {
    await userStore.setTokenRetrieveProfile()
    await loadLeaderboard()
    await loadHistory()
    await loadSummary()
    hasBootstrapped.value = true
  })()
})
</script>

<style scoped>
.leaderboard-page {
  --surface-border: #d8deec;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --heading: #182130;
  --text-muted: #5e6b82;
  --control-border: #ccd6e4;
  --control-bg: #eef2ff;
  --control-hover: #e2e8ff;
  --control-text: #243041;
  --active-border: #667eea;
  --active-bg: #dbe4ff;
  --spinner-track: rgba(99, 102, 241, 0.18);
  --spinner-top: #6366f1;
  --state-error-border: color-mix(in srgb, #b42318 35%, var(--surface-border));
  --rank-color: #b7791f;
  --mode-online-bg: rgba(37, 99, 235, 0.14);
  --mode-online-text: #1d4ed8;
  --mode-tournament-bg: rgba(124, 58, 237, 0.12);
  --mode-tournament-text: #7c3aed;
  --result-win-bg: rgba(22, 163, 74, 0.12);
  --result-win-text: #15803d;
  --result-loss-bg: rgba(220, 38, 38, 0.12);
  --result-loss-text: #b91c1c;
  --result-draw-bg: rgba(100, 116, 139, 0.12);
  --result-draw-text: #475569;
  --progress-gradient: linear-gradient(90deg, #5cd4ff 0%, #9f7bff 100%);
  --achievement-card-unlocked-border: color-mix(in srgb, #15803d 45%, var(--surface-border));
  --achievement-card-unlocked-ring: 0 0 0 1px rgba(84, 166, 119, 0.12) inset;
  --achievement-badge-bg: rgba(100, 116, 139, 0.12);
  --achievement-badge-text: var(--text-muted);
  --achievement-badge-unlocked-bg: rgba(22, 163, 74, 0.14);
  --achievement-badge-unlocked-text: #15803d;
  color: var(--heading);
}

.leaderboard-page-dark {
  --surface-border: #1a1a2e;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.78);
  --heading: #f4f4ff;
  --text-muted: #9b9bc7;
  --control-border: #2e2e56;
  --control-bg: #1d1d38;
  --control-hover: #26264a;
  --control-text: #f0f0ff;
  --active-border: #7b7be0;
  --active-bg: #2f2f58;
  --spinner-track: rgba(165, 180, 252, 0.28);
  --spinner-top: #a5b4fc;
  --state-error-border: color-mix(in srgb, #8d3c4d 42%, var(--surface-border));
  --rank-color: #f7d774;
  --mode-online-bg: rgba(26, 74, 95, 0.32);
  --mode-online-text: #87d8ff;
  --mode-tournament-bg: rgba(84, 46, 102, 0.32);
  --mode-tournament-text: #d9a3ff;
  --result-win-bg: rgba(32, 99, 63, 0.32);
  --result-win-text: #9bffb4;
  --result-loss-bg: rgba(112, 38, 59, 0.32);
  --result-loss-text: #ffb1c3;
  --result-draw-bg: rgba(89, 89, 125, 0.32);
  --result-draw-text: #d3d3f0;
  --achievement-card-unlocked-ring: 0 0 0 1px rgba(41, 122, 71, 0.16) inset;
  --achievement-badge-bg: rgba(89, 89, 125, 0.2);
  --achievement-badge-text: #d3d3f0;
  --achievement-badge-unlocked-bg: rgba(41, 122, 71, 0.22);
  --achievement-badge-unlocked-text: #a8ffca;
}

.page-tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.content-card,
.state-card {
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  background: var(--surface-bg);
  color: var(--heading);
}

.section-header h2,
.state-title,
.history-title {
  margin: 8px 0;
  color: var(--heading);
}

.section-copy,
.state-copy,
.history-date {
  margin: 0;
  color: var(--text-muted);
  line-height: 1.5;
}

.inline-status {
  margin-left: 0.5rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  vertical-align: middle;
}

.inline-spinner {
  width: 14px;
  height: 14px;
  border-radius: 999px;
  border: 2px solid var(--spinner-track);
  border-top-color: var(--spinner-top);
  animation: stats-spin 0.8s linear infinite;
}

.action-button,
.tab-button {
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
  transition: background 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
}

.action-button:hover,
.tab-button:hover {
  background: var(--control-hover);
}

.action-button-secondary {
  background: transparent;
}

.content-card,
.state-card {
  padding: 22px;
}

.state-card-error {
  border-color: var(--state-error-border);
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 18px;
}

.tab-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tab-button-active {
  border-color: var(--active-border);
  background: var(--active-bg);
}

.leaderboard-table {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.leaderboard-row {
  display: grid;
  grid-template-columns: 52px minmax(0, 2fr) repeat(3, minmax(0, 1fr));
  gap: 12px;
  align-items: center;
  padding: 14px 16px;
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  background: var(--surface-bg-soft);
  color: var(--control-text);
  font-family: monospace;
  font-size: 13px;
}

.leaderboard-row-head {
  background: color-mix(in srgb, var(--surface-bg-soft) 88%, var(--surface-border));
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

.rank-cell {
  font-size: 18px;
  font-weight: 700;
  color: var(--rank-color);
}

.player-cell {
  color: var(--heading);
  font-weight: 600;
}

.history-list {
  display: grid;
  gap: 12px;
}

.history-card {
  padding: 18px;
  border: 1px solid var(--surface-border);
  border-radius: 14px;
  background: var(--surface-bg-soft);
}

.history-card-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
  margin-bottom: 14px;
}

.history-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.mode-pill,
.result-pill {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-family: monospace;
  border: 1px solid var(--control-border);
}

.mode-pill-online {
  background: var(--mode-online-bg);
  color: var(--mode-online-text);
}

.mode-pill-tournament {
  background: var(--mode-tournament-bg);
  color: var(--mode-tournament-text);
}

.result-pill-win {
  background: var(--result-win-bg);
  color: var(--result-win-text);
}

.result-pill-loss {
  background: var(--result-loss-bg);
  color: var(--result-loss-text);
}

.result-pill-draw {
  background: var(--result-draw-bg);
  color: var(--result-draw-text);
}

.history-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px;
}

.history-item {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.meta-label {
  color: var(--text-muted);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 11px;
}

.card-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-top: 14px;
}

.achievements-layout {
  display: grid;
  gap: 16px;
}

.progress-card,
.achievement-card {
  border: 1px solid var(--surface-border);
  border-radius: 14px;
  background: var(--surface-bg-soft);
  padding: 18px;
}

.progress-card-head,
.achievement-card-top {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: flex-start;
}

.progress-title,
.achievement-title {
  margin: 6px 0 0;
  color: var(--heading);
}

.progress-target,
.progress-copy,
.achievement-copy {
  margin: 0;
  color: var(--text-muted);
  line-height: 1.5;
}

.progress-track {
  margin: 16px 0 10px;
  width: 100%;
  height: 12px;
  border-radius: 999px;
  background: color-mix(in srgb, var(--surface-bg-soft) 70%, var(--surface-border));
  overflow: hidden;
  border: 1px solid var(--surface-border);
}

.progress-fill {
  height: 100%;
  border-radius: inherit;
  background: var(--progress-gradient);
}

.progress-stats-grid,
.achievement-grid {
  display: grid;
  gap: 12px;
}

.progress-stats-grid {
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  margin-top: 16px;
}

.achievement-grid {
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}

.achievement-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.achievement-card-unlocked {
  border-color: var(--achievement-card-unlocked-border);
  box-shadow: var(--achievement-card-unlocked-ring);
}

.achievement-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 6px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-family: monospace;
  border: 1px solid var(--control-border);
  color: var(--achievement-badge-text);
  background: var(--achievement-badge-bg);
}

.achievement-badge-unlocked {
  border-color: var(--achievement-card-unlocked-border);
  color: var(--achievement-badge-unlocked-text);
  background: var(--achievement-badge-unlocked-bg);
}

/* Mobile leaderboard cards: hidden on desktop */
.lb-cards {
  display: none;
  flex-direction: column;
  gap: 10px;
}

.lb-card {
  padding: 16px;
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  background: var(--surface-bg-soft);
  display: flex;
  flex-direction: column;
  gap: 0;
  font-family: monospace;
  font-size: 13px;
}

.lb-card-top {
  display: flex;
  align-items: center;
  gap: 14px;
  padding-bottom: 12px;
}

.lb-rank {
  font-size: 28px;
  font-weight: 700;
  color: var(--rank-color);
  min-width: 36px;
  line-height: 1;
  text-align: center;
  flex-shrink: 0;
}

.lb-username {
  font-size: 16px;
  font-weight: 700;
  color: var(--heading);
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.lb-card-stats {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0;
  border-top: 1px solid var(--surface-border);
  padding-top: 12px;
}

.lb-stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 5px;
  text-align: center;
  padding: 0 4px;
}

.lb-stat + .lb-stat {
  border-left: 1px solid var(--surface-border);
}


.lb-stat-value {
  font-size: 16px;
  color: var(--heading);
}

@media (max-width: 860px) {
  .section-header,
  .history-card-top {
    flex-direction: column;
  }

  .leaderboard-table {
    display: none;
  }

  .lb-cards {
    display: flex;
  }
}

@keyframes stats-spin {
  to {
    transform: rotate(360deg);
  }
}
</style>
