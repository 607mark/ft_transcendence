<template>
  <div class="game-page" :class="{ 'game-page-dark': isDark }">

    <!-- ── LOBBY ──────────────────────────────────────────────────── -->
    <div v-if="showLobby" class="lobby-card">

      <div class="lobby-topbar">
        <UButton
          icon="i-lucide-arrow-left"
          :label="lobbyBackLabel"
          color="neutral"
          variant="ghost"
          :to="selectedMode === null ? '/' : undefined"
          @click="selectedMode !== null && handleLobbyBack()"
        />
        <p class="lobby-eyebrow">Game Lobby</p>
        <div class="lobby-topbar-spacer" />
      </div>

      <!-- mode tiles -->
      <template v-if="selectedMode === null">
        <h1 class="lobby-title">Choose game mode</h1>
        <div class="mode-tiles">
          <button class="mode-tile" type="button" @click="selectMode('local')">
            <span class="mode-tile-label">Local</span>
            <span class="mode-tile-hint">Same keyboard</span>
          </button>
          <button class="mode-tile" type="button" @click="selectMode('online')">
            <span class="mode-tile-label">Online</span>
            <span class="mode-tile-hint">Room code</span>
          </button>
          <button class="mode-tile" type="button" @click="selectMode('tournament')">
            <span class="mode-tile-label">Tournament</span>
            <span class="mode-tile-hint">Brackets</span>
          </button>
        </div>
      </template>

      <GameLobbyLocal
        v-else-if="selectedMode === 'local'"
        v-model:panel-open="showCustomizationPanel"
        :settings="gameSettings"
        :is-logged-in="isLoggedIn"
        :is-loading="isLoadingGameSettings"
        :is-saving="isSavingGameSettings"
        :has-unsaved="hasUnsavedGameSettings"
        @update:settings="gameSettings = $event"
        @reset="resetGameSettings"
        @save="saveGameSettings(closeCustomizationPanel)"
        @start="startLocalGame"
      />

      <GameLobbyOnline
        v-else-if="selectedMode === 'online'"
        v-model:step="onlineStep"
        v-model:panel-open="showCustomizationPanel"
        :is-logged-in="isLoggedIn"
        :auth-token="authToken"
        :settings="gameSettings"
        :is-loading="isLoadingGameSettings"
        :is-saving="isSavingGameSettings"
        :has-unsaved="hasUnsavedGameSettings"
        @update:settings="gameSettings = $event"
        @reset="resetGameSettings"
        @save="saveGameSettings(closeCustomizationPanel)"
      />

      <GameLobbyTournament
        v-else-if="selectedMode === 'tournament'"
        :is-logged-in="isLoggedIn"
        :auth-token="authToken"
      />
    </div>

    <!-- ── IN-GAME ─────────────────────────────────────────────────── -->
    <template v-else>
      <div v-if="showOnlineAuthPrompt" class="auth-room-card">
        <p class="auth-room-title">Online match locked</p>
        <p class="auth-room-description">
          Log in or create an account to join room <strong>{{ roomId }}</strong>.
        </p>
        <div class="auth-room-actions">
          <button class="lobby-button" type="button" @click="goToLogin">Log in</button>
          <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">Sign up</button>
        </div>
      </div>

      <template v-else>
        <div class="game-topbar">
          <UButton
            icon="i-lucide-arrow-left"
            label="Back"
            color="neutral"
            variant="ghost"
            @click="isOnlineMode ? leaveRoom() : router.push('/game')"
          />
          <div v-if="isOnlineMode && roomId && onlineSnapshot.connectionState !== 'error'" class="room-pill">
            <span class="room-pill-code">{{ roomId }}</span>
            <span class="room-pill-sep">·</span>
            <span class="room-pill-status">{{ statusLabel }}</span>
            <button class="room-pill-btn" type="button" @click="copyRoomCode">
              <UIcon name="i-lucide-copy" style="width:11px;height:11px" />Code
            </button>
            <button class="room-pill-btn" type="button" @click="copyRoomLink">
              <UIcon name="i-lucide-copy" style="width:11px;height:11px" />Link
            </button>
            <button class="room-pill-btn room-pill-btn-danger" type="button" @click="leaveRoom">Leave</button>
          </div>
        </div>

        <div v-if="isOnlineMode && onlineSnapshot.connectionState === 'error'" class="auth-room-card">
          <p class="auth-room-title">Connection failed</p>
          <p class="auth-room-description">{{ onlineSnapshot.errorMessage || 'Could not connect to this room.' }}</p>
        </div>

        <template v-else>
          <div
            v-if="isOnlineMode && onlineSnapshot.connectionState !== 'playing'"
            class="room-panel"
          >
            <p class="room-panel-title">{{ onlinePanelTitle }}</p>
            <p class="room-panel-description">{{ onlinePanelDescription }}</p>
          </div>

          <canvas ref="canvasRef" class="game-canvas" />

          <div v-if="isOnlineMode && matchEndMessage" class="notice">{{ matchEndMessage }}</div>
          <div v-if="isOnlineMode && onlineSnapshot.infoMessage" class="notice">{{ onlineSnapshot.infoMessage }}</div>

          <div v-if="isTouchDevice && onlineSnapshot.connectionState !== 'error'" class="mobile-controls-wrapper">
            <div v-if="!isOnlineMode" class="mobile-controls-row">
              <div class="mobile-controls-col">
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('w', true)" @pointerup.prevent="handleVirtualKey('w', false)" @pointercancel.prevent="handleVirtualKey('w', false)" @contextmenu.prevent>P1 UP</button>
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('s', true)" @pointerup.prevent="handleVirtualKey('s', false)" @pointercancel.prevent="handleVirtualKey('s', false)" @contextmenu.prevent>P1 DOWN</button>
              </div>
              <div class="mobile-controls-col">
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowUp', true)" @pointerup.prevent="handleVirtualKey('ArrowUp', false)" @pointercancel.prevent="handleVirtualKey('ArrowUp', false)" @contextmenu.prevent>P2 UP</button>
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowDown', true)" @pointerup.prevent="handleVirtualKey('ArrowDown', false)" @pointercancel.prevent="handleVirtualKey('ArrowDown', false)" @contextmenu.prevent>P2 DOWN</button>
              </div>
            </div>
            <div v-else class="mobile-controls-row">
              <div class="mobile-controls-col">
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowUp', true)" @pointerup.prevent="handleVirtualKey('ArrowUp', false)" @pointercancel.prevent="handleVirtualKey('ArrowUp', false)" @contextmenu.prevent>UP</button>
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowDown', true)" @pointerup.prevent="handleVirtualKey('ArrowDown', false)" @pointercancel.prevent="handleVirtualKey('ArrowDown', false)" @contextmenu.prevent>DOWN</button>
              </div>
            </div>
          </div>

          <div class="controls">
            <div v-if="!isOnlineMode" class="controls-group">
              <span class="controls-label">Player 1</span>
              <span><kbd>W</kbd> up &nbsp; <kbd>S</kbd> down</span>
            </div>
            <div v-if="!isOnlineMode" class="controls-separator" />
            <div v-if="!isOnlineMode" class="controls-group">
              <span class="controls-label">Player 2</span>
              <span><kbd>↑</kbd> up &nbsp; <kbd>↓</kbd> down</span>
            </div>
            <div class="controls-separator" />
            <div class="controls-group">
              <span class="controls-label">{{ isOnlineMode ? 'Online controls' : 'Game' }}</span>
              <span v-if="isOnlineMode"><kbd>W</kbd>/<kbd>↑</kbd> up &nbsp; <kbd>S</kbd>/<kbd>↓</kbd> down</span>
              <span v-else>First to 11 points wins</span>
            </div>
          </div>
        </template>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { LocalGame } from '../../game/LocalGame'
import { OnlineGame, type OnlineGameSnapshot } from '../../game/OnlineGame'
import { useGameSettings } from '@/composables/useGameSettings'
import { useUserStore } from '@/stores/user'

definePageMeta({ layout: false })

type RunningGame = { stop: () => void; setVirtualKey?: (key: string, isDown: boolean) => void }

const canvasRef = ref<HTMLCanvasElement | null>(null)
const route = useRoute()
const router = useRouter()
const toast = useAppToast()
const userStore = useUserStore()
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')
const isTouchDevice = ref(false)

const selectedMode = ref<null | 'local' | 'online' | 'tournament'>(null)
const onlineStep = ref<'choose' | 'host' | 'join'>('choose')
const showCustomizationPanel = ref(false)

const isLoggedIn = computed(() => userStore.isLoggedIn)
const authToken = computed(() => (isLoggedIn.value ? userStore.getToken : ''))

const {
  isLoadingGameSettings, isSavingGameSettings,
  gameSettings, hasUnsavedGameSettings,
  loadGameSettings, resetGameSettings, discardGameSettings, saveGameSettings,
} = useGameSettings(authToken, isLoggedIn)

const roomId = computed(() => {
  const value = route.query.room
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : null
})

const isLocalMode = computed(() => route.query.mode === 'local')
const isOnlineMode = computed(() => roomId.value !== null)
const showLobby = computed(() => !isLocalMode.value && !isOnlineMode.value)
const showOnlineAuthPrompt = computed(() => isOnlineMode.value && onlineSnapshot.value.errorCode === 'AUTH_REQUIRED')

const authRedirectPath = computed(() => {
  if (isOnlineMode.value || isLocalMode.value) return route.fullPath || '/game'
  if (selectedMode.value === 'local') return '/game?lobby=local'
  if (selectedMode.value === 'tournament') return '/game?lobby=tournament'
  if (selectedMode.value === 'online') {
    if (onlineStep.value === 'host') return '/game?lobby=online-host'
    if (onlineStep.value === 'join') return '/game?lobby=online-join'
    return '/game?lobby=online'
  }
  return route.fullPath || '/game'
})

const lobbyBackLabel = computed(() => {
  if (selectedMode.value === null) return 'Home'
  if (selectedMode.value === 'online' && onlineStep.value !== 'choose') return 'Online'
  return 'Modes'
})

const onlineSnapshot = ref<OnlineGameSnapshot>({
  connectionState: 'connecting', roomId: '', playerNumber: null, connectedPlayers: 0,
  resumed: false, gameState: null, score: [0, 0],
  errorCode: null, errorMessage: null, infoMessage: null, matchEndReason: null,
})

const statusLabel = computed(() => {
  const s = onlineSnapshot.value.connectionState
  return s === 'connecting' ? 'Connecting' : s === 'waiting' ? 'Waiting' : s === 'ready' ? 'Ready'
    : s === 'playing' ? 'Playing' : s === 'disconnected' ? 'Disconnected'
    : s === 'finished' ? 'Finished' : 'Error'
})

const onlinePanelTitle = computed(() => {
  const s = onlineSnapshot.value.connectionState
  return s === 'connecting' ? 'Connecting' : s === 'waiting' ? 'Waiting room' : s === 'ready' ? 'Room ready'
    : s === 'playing' ? 'Match in progress' : s === 'disconnected' ? 'Waiting for reconnect'
    : s === 'finished' ? 'Match finished' : 'Connection error'
})

const onlinePanelDescription = computed(() => {
  const s = onlineSnapshot.value.connectionState
  return s === 'connecting' ? 'Connecting to the match.'
    : s === 'waiting' ? 'Waiting for a second player to join this room.'
    : s === 'ready' ? 'Both players are here. Starting now.'
    : s === 'playing' ? 'Live match.'
    : s === 'disconnected' ? 'Waiting for the disconnected player to come back.'
    : s === 'finished' ? 'The room stays open until you leave it.'
    : onlineSnapshot.value.errorMessage || 'Could not connect to the match.'
})

const matchEndMessage = computed(() => {
  switch (onlineSnapshot.value.matchEndReason) {
    case 'score':              return 'Match finished.'
    case 'left_match':         return 'Match finished: opponent left the match.'
    case 'disconnect_timeout': return 'Match finished: opponent did not reconnect in time.'
    default:                   return null
  }
})

let game: RunningGame | null = null

function stopGame() { game?.stop(); game = null }

function handleVirtualKey(key: string, isDown: boolean) {
  game?.setVirtualKey?.(key, isDown)
}

function resetOnlineSnapshot(nextRoomId: string | null) {
  onlineSnapshot.value = {
    connectionState: 'connecting', roomId: nextRoomId ?? '', playerNumber: null,
    connectedPlayers: 0, resumed: false, gameState: null, score: [0, 0],
    errorCode: null, errorMessage: null, infoMessage: null, matchEndReason: null,
  }
}

async function mountGame() {
  stopGame()
  const nextRoomId = roomId.value
  if (showLobby.value) return
  if (nextRoomId) resetOnlineSnapshot(nextRoomId)
  await nextTick()
  if (!canvasRef.value) return

  if (!nextRoomId) {
    const localGame = new LocalGame(canvasRef.value, gameSettings.value)
    game = localGame
    localGame.start()
    return
  }

  if (!authToken.value) {
    onlineSnapshot.value = { ...onlineSnapshot.value, connectionState: 'error', errorCode: 'AUTH_REQUIRED', errorMessage: 'Login required for online mode.', infoMessage: null }
    return
  }

  const onlineGame = new OnlineGame({
    canvas: canvasRef.value,
    roomId: nextRoomId,
    token: authToken.value,
    onUpdate: (snapshot) => { onlineSnapshot.value = snapshot },
  })
  game = onlineGame
  onlineGame.start()
}

async function startLocalGame() {
  await router.push({ path: '/game', query: { mode: 'local' } })
}

async function leaveRoom() {
  await router.push({ path: '/game' })
}

async function goToLogin() {
  await router.push({ path: '/login', query: { redirect: authRedirectPath.value } })
}

async function goToSignup() {
  await router.push({ path: '/signup', query: { redirect: authRedirectPath.value } })
}

async function copyToClipboard(value: string, successTitle: string) {
  try {
    await navigator.clipboard.writeText(value)
    toast.add({ title: successTitle, description: value, color: 'success', duration: 2500 })
  } catch {
    toast.add({ title: 'Copy failed', description: 'Clipboard access is unavailable in this browser or context.', color: 'error', duration: 5000 })
  }
}

function copyRoomLink() {
  if (!roomId.value) return
  copyToClipboard(`${window.location.origin}/game?room=${encodeURIComponent(roomId.value)}`, 'Room link copied')
}

function copyRoomCode() {
  if (!roomId.value) return
  copyToClipboard(roomId.value, 'Room code copied')
}

function selectMode(mode: 'local' | 'online' | 'tournament') {
  selectedMode.value = mode
  showCustomizationPanel.value = false
}

function closeCustomizationPanel() {
  showCustomizationPanel.value = false
}

function backToModes() {
  discardGameSettings()
  showCustomizationPanel.value = false
  selectedMode.value = null
}

function handleLobbyBack() {
  if (selectedMode.value === 'online' && onlineStep.value !== 'choose') {
    discardGameSettings()
    showCustomizationPanel.value = false
    onlineStep.value = 'choose'
  } else {
    backToModes()
  }
}

function restoreLobbySubview() {
  const lobby = route.query.lobby
  if (typeof lobby !== 'string') return
  if (lobby === 'local') { selectedMode.value = 'local'; onlineStep.value = 'choose' }
  else if (lobby === 'online') { selectedMode.value = 'online'; onlineStep.value = 'choose' }
  else if (lobby === 'online-host') { selectedMode.value = 'online'; onlineStep.value = 'host' }
  else if (lobby === 'online-join') { selectedMode.value = 'online'; onlineStep.value = 'join' }
  else if (lobby === 'tournament') { selectedMode.value = 'tournament'; onlineStep.value = 'choose' }
}

onMounted(() => {
  if (typeof window !== 'undefined') {
    isTouchDevice.value = window.matchMedia('(pointer: coarse)').matches || (navigator.maxTouchPoints || 0) > 0
  }
  restoreLobbySubview()
  void (async () => {
    await userStore.setTokenRetrieveProfile()
    await loadGameSettings()
    await mountGame()
  })()
})

onUnmounted(() => stopGame())

watch(roomId, () => {
  if (showLobby.value) { showCustomizationPanel.value = false; selectedMode.value = null; onlineStep.value = 'choose' }
  void mountGame()
})

watch(isLocalMode, () => {
  if (showLobby.value) { showCustomizationPanel.value = false; selectedMode.value = null; onlineStep.value = 'choose' }
  void mountGame()
})
</script>

<style scoped>
.game-page {
  --page-bg: #f6f8fc;
  --surface-border: #d8deec;
  --surface-border-strong: #ccd6e4;
  --surface-border-accent: #d2d9e8;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --surface-bg-strong: rgba(244, 247, 252, 0.98);
  --text-body: #475467;
  --text-heading: #182130;
  --text-subtle: #7f8aa3;
  --text-link: #2563eb;
  --text-link-hover: #1d4ed8;
  --control-border: #ccd6e4;
  --control-bg: #eef2ff;
  --control-text: #243041;
  --button-border: #ccd6e4;
  --button-bg: #e9efff;
  --button-hover: #dbe4ff;
  --button-text: #243041;
  --danger-border: #d7a2af;
  --danger-bg: #fff1f2;
  --danger-bg-hover: #ffe4e8;
  --danger-text: #9f1239;
  --status-muted: #64748b;
  --status-label-text: #7f8aa3;
  --notice-text: #667085;
  --error-text: #b42318;
  --controls-text: #667085;
  --controls-label-text: #7f8aa3;
  --popup-shadow: 0 14px 40px rgba(15, 23, 42, 0.12);
  --backdrop-bg: rgba(15, 23, 42, 0.14);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--page-bg);
  gap: 20px;
  padding: 16px;
  box-sizing: border-box;
}

.game-page-dark {
  --page-bg: #05050a;
  --surface-border: #1a1a2e;
  --surface-border-strong: #252540;
  --surface-border-accent: #272749;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.85);
  --surface-bg-strong: rgba(10, 10, 18, 0.98);
  --text-body: #c8c8e8;
  --text-heading: #f4f4ff;
  --text-subtle: #6e6ea0;
  --text-link: rgba(191, 219, 254, 0.92);
  --text-link-hover: #f8fbff;
  --control-border: #252540;
  --control-bg: #111120;
  --control-text: #d8d8f0;
  --button-border: #2e2e56;
  --button-bg: #1d1d38;
  --button-hover: #26264a;
  --button-text: #f0f0ff;
  --danger-border: #74313c;
  --danger-bg: #2b1318;
  --danger-bg-hover: #38171e;
  --danger-text: #ffdbe0;
  --status-muted: #7d7da8;
  --status-label-text: #7070a0;
  --notice-text: #9b9bc7;
  --error-text: #ff8d8d;
  --controls-text: #6e6ea0;
  --controls-label-text: #54547a;
  --popup-shadow: 0 14px 40px rgba(0, 0, 0, 0.45);
  --backdrop-bg: rgba(2, 6, 23, 0.36);
}

/* ── Lobby card ─────────────────────────────────────────────── */

.lobby-card {
  position: relative;
  width: min(540px, 100%);
  padding: 24px;
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  background: var(--surface-bg);
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: var(--text-body);
  font-family: monospace;
}

.lobby-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.lobby-topbar-spacer { width: 72px; }

.lobby-eyebrow {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
  color: var(--text-subtle);
}

/* ── Mode tiles ─────────────────────────────────────────────── */

.lobby-title { margin: 0; font-size: 22px; color: var(--text-heading); text-align: center; }

.mode-tiles    { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }

.mode-tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 20px 12px;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  background: var(--surface-bg-soft);
  color: var(--text-heading);
  font-family: monospace;
  cursor: pointer;
  transition: background 0.12s ease, border-color 0.12s ease;
}

.mode-tile:hover { background: var(--button-hover); border-color: var(--control-border); }
.mode-tile-label { font-size: 15px; font-weight: 600; }
.mode-tile-hint  { font-size: 11px; color: var(--text-subtle); text-transform: uppercase; letter-spacing: 0.06em; }

/* ── In-game ────────────────────────────────────────────────── */

.game-topbar { width: min(800px, 100%); display: flex; align-items: center; gap: 12px; }

.room-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid var(--surface-border);
  border-radius: 999px;
  background: var(--surface-bg);
  font-family: monospace;
  font-size: 13px;
  color: var(--text-body);
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.room-pill-code   { font-weight: 700; letter-spacing: 0.1em; color: var(--text-heading); }
.room-pill-sep    { color: var(--text-subtle); }
.room-pill-status { color: var(--text-subtle); text-transform: uppercase; font-size: 11px; letter-spacing: 0.08em; }

.room-pill-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border: 1px solid var(--control-border);
  border-radius: 6px;
  background: transparent;
  color: var(--control-text);
  font-family: monospace;
  font-size: 11px;
  cursor: pointer;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
  -webkit-tap-highlight-color: transparent;
}

.room-pill-btn:hover { background: var(--button-hover); }
.room-pill-btn-danger { border-color: var(--danger-border); color: var(--danger-text); }
.room-pill-btn-danger:hover { background: var(--danger-bg); }

.auth-room-card {
  width: min(480px, 100%);
  padding: 22px 24px;
  border: 1px solid var(--surface-border-strong);
  border-radius: 10px;
  background: var(--surface-bg);
  color: var(--text-body);
  font-family: monospace;
  text-align: center;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.auth-room-title       { margin: 0 0 8px; color: var(--text-heading); font-size: 18px; }
.auth-room-description { margin: 0; color: var(--text-body); line-height: 1.5; }

.auth-room-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 16px;
}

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

.room-panel {
  width: min(800px, 100%);
  padding: 12px 16px;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  background: var(--surface-bg);
  color: var(--text-body);
  font-family: monospace;
  text-align: center;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.room-panel-title       { margin: 0 0 4px; color: var(--text-heading); font-size: 14px; }
.room-panel-description { margin: 0; color: var(--text-body); font-size: 13px; line-height: 1.5; }

.game-canvas {
  display: block;
  width: min(800px, 100%);
  aspect-ratio: 800 / 600;
  border: 1px solid var(--surface-border);
  border-radius: 6px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.notice {
  color: var(--notice-text);
  font-family: monospace;
  font-size: 13px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.controls {
  display: flex;
  align-items: center;
  gap: 20px;
  color: var(--controls-text);
  font-family: monospace;
  font-size: 13px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.controls-group { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.controls-label { font-size: 11px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--controls-label-text); }
.controls-separator { width: 1px; height: 32px; background: var(--button-hover); }

kbd {
  display: inline-block;
  background: var(--control-bg);
  border: 1px solid var(--control-border);
  border-bottom-width: 2px;
  border-radius: 4px;
  padding: 1px 6px;
  font-size: 12px;
  font-family: monospace;
  color: var(--text-subtle);
  line-height: 1.6;
}

.mobile-controls-wrapper {
  width: min(800px, 100%);
  margin-top: 10px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.mobile-controls-row { display: flex; justify-content: space-between; align-items: stretch; gap: 10px; width: 100%; }
.mobile-controls-col { display: flex; flex-direction: column; gap: 10px; flex: 1; }

.mobile-btn {
  flex: 1;
  min-height: 64px;
  padding: 10px;
  border: 1px solid var(--control-border);
  border-radius: 8px;
  background: var(--surface-bg);
  color: var(--text-heading);
  font-family: monospace;
  font-size: 16px;
  font-weight: bold;
  touch-action: none;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
  -webkit-tap-highlight-color: transparent;
  cursor: pointer;
}

.mobile-btn:active { background: var(--button-hover); }

@media (max-width: 480px) {
  .mode-tiles { grid-template-columns: 1fr; }
  .controls { flex-direction: column; }
  .controls-separator { width: 100%; height: 1px; }
  .room-pill { flex-wrap: wrap; border-radius: 10px; }
}
</style>
