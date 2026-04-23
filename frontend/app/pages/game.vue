<template>
  <div class="game-page" :class="{ 'game-page-dark': isDark }">
    <div v-if="showLobby" class="lobby-card">
      <div class="lobby-header">
        <div class="lobby-header-top">
          <p class="lobby-eyebrow">Game Lobby</p>
          <button
            class="settings-toggle"
            type="button"
            aria-label="Open customization settings"
            @click="toggleCustomizationPanel"
          >
            <UIcon name="i-lucide-settings" style="width:18px;height:18px" />
          </button>
        </div>
        <h1>Choose how you want to play</h1>
        <p class="lobby-description">
          Start a local match on this machine or join an online room with another player.
        </p>
        <NuxtLink class="lobby-help-link" to="/how-to-play">
          Read the rules and win conditions
        </NuxtLink>
      </div>

      <div class="lobby-section">
        <div class="lobby-section-copy">
          <span class="status-label">Local</span>
          <p>Play on one keyboard with both paddles controlled in the browser</p>
        </div>
        <button class="lobby-button" type="button" @click="startLocalGame">
          Start local game
        </button>
      </div>

      <div class="lobby-section">
        <div class="lobby-section-copy">
          <span class="status-label">Online</span>
          <p>{{ isLoggedIn ? 'Create a backend room code automatically or enter one to join an existing room.' : 'Online matches require login or signup before joining a room.' }}</p>
        </div>

        <div v-if="!isLoggedIn" class="auth-room-actions">
          <button class="lobby-button" type="button" @click="goToLogin">
            Log in
          </button>
          <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">
            Sign up
          </button>
        </div>
        <div v-else-if="showJoinRoomInput" class="lobby-room-form">
          <input
            v-model="roomDraft"
            class="lobby-input"
            type="text"
            placeholder="AB12"
            maxlength="4"
            autocapitalize="characters"
            @input="onRoomInput"
            @keyup.enter="joinOnlineRoom"
          >
          <div class="lobby-actions">
            <button class="lobby-button lobby-button-secondary" type="button" @click="cancelJoinRoom">
              Cancel
            </button>
            <button class="lobby-button" type="button" :disabled="!canJoinRoom" @click="joinOnlineRoom">
              Join room
            </button>
          </div>
        </div>
        <div v-else class="lobby-actions">
          <button class="lobby-button lobby-button-secondary" type="button" @click="createRoom">
            Create room
          </button>
          <button class="lobby-button" type="button" @click="openJoinRoom">
            Join room
          </button>
        </div>
      </div>

      <div
        v-if="showCustomizationPanel"
        class="settings-backdrop"
        aria-hidden="true"
        @click="closeCustomizationPanel"
      />

      <div v-if="showCustomizationPanel" class="settings-popover">
        <div class="settings-popover-header">
          <div>
            <p class="settings-popover-title">Customization</p>
            <p class="settings-popover-copy">
              Save your speeds and colors before starting a local match or creating an online room.
              Existing open rooms keep their previous settings snapshot.
            </p>
          </div>
          <button class="settings-close" type="button" aria-label="Close settings" @click="closeCustomizationPanel">
            <UIcon name="i-lucide-x" style="width:16px;height:16px" />
          </button>
        </div>

        <div v-if="!isLoggedIn" class="auth-room-actions">
          <button class="lobby-button" type="button" @click="goToLogin">
            Log in
          </button>
          <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">
            Sign up
          </button>
        </div>

        <div v-else class="settings-panel">
          <div class="settings-grid">
            <label class="settings-field">
              <span class="settings-label">Ball speed</span>
              <input
                v-model.number="gameSettings.ballSpeed"
                class="settings-range"
                type="range"
                min="150"
                max="600"
                step="10"
              >
              <span class="settings-value">{{ gameSettings.ballSpeed }}</span>
            </label>

            <label class="settings-field">
              <span class="settings-label">Paddle speed</span>
              <input
                v-model.number="gameSettings.paddleSpeed"
                class="settings-range"
                type="range"
                min="200"
                max="800"
                step="10"
              >
              <span class="settings-value">{{ gameSettings.paddleSpeed }}</span>
            </label>

            <label class="settings-field settings-field-color">
              <span class="settings-label">Background</span>
              <div class="settings-color-row">
                <input v-model="gameSettings.backgroundColor" class="settings-color-input" type="color">
                <code class="settings-color-code">{{ gameSettings.backgroundColor }}</code>
              </div>
            </label>

            <label class="settings-field settings-field-color">
              <span class="settings-label">Center line</span>
              <div class="settings-color-row">
                <input v-model="gameSettings.centerLineColor" class="settings-color-input" type="color">
                <code class="settings-color-code">{{ gameSettings.centerLineColor }}</code>
              </div>
            </label>

            <label class="settings-field settings-field-color">
              <span class="settings-label">Paddle</span>
              <div class="settings-color-row">
                <input v-model="gameSettings.paddleColor" class="settings-color-input" type="color">
                <code class="settings-color-code">{{ gameSettings.paddleColor }}</code>
              </div>
            </label>

            <label class="settings-field settings-field-color">
              <span class="settings-label">Ball</span>
              <div class="settings-color-row">
                <input v-model="gameSettings.ballColor" class="settings-color-input" type="color">
                <code class="settings-color-code">{{ gameSettings.ballColor }}</code>
              </div>
            </label>
          </div>

          <div class="settings-preview">
            <span class="status-label">Preview</span>
            <div
              class="settings-preview-canvas"
              :style="{
                background: gameSettings.backgroundColor,
                borderColor: gameSettings.centerLineColor
              }"
            >
              <span
                class="settings-preview-line"
                :style="{ background: gameSettings.centerLineColor }"
              />
              <span
                class="settings-preview-paddle settings-preview-paddle-left"
                :style="{ background: gameSettings.paddleColor }"
              />
              <span
                class="settings-preview-paddle settings-preview-paddle-right"
                :style="{ background: gameSettings.paddleColor }"
              />
              <span
                class="settings-preview-ball"
                :style="{ background: gameSettings.ballColor, boxShadow: `0 0 14px ${gameSettings.ballColor}` }"
              />
            </div>
          </div>

          <div class="lobby-actions settings-actions">
            <button
              class="lobby-button lobby-button-secondary"
              type="button"
              :disabled="isLoadingGameSettings || isSavingGameSettings"
              @click="resetGameSettingsForm"
            >
              Restore defaults
            </button>
            <button
              class="lobby-button"
              type="button"
              :disabled="isLoadingGameSettings || isSavingGameSettings || !hasUnsavedGameSettings"
              @click="saveGameSettings"
            >
              {{ isSavingGameSettings ? 'Saving…' : 'Save settings' }}
            </button>
          </div>
        </div>
      </div>
      <div class="lobby-section">
        <div class="lobby-section-copy">
          <span class="status-label">Tournaments</span>
          <p>Browse admin-created tournaments, register for open brackets, and inspect current matchups.</p>
        </div>
        <NuxtLink class="lobby-button lobby-button-secondary" to="/tournaments">
          Browse tournaments
        </NuxtLink>
      </div>
    </div>

    <template v-else>
      <div v-if="roomId && !showOnlineAuthPrompt" class="room-code-banner">
        <span class="status-label">Room Code</span>
        <span class="room-code-value">{{ roomId }}</span>
        <div v-if="isOnlineMode" class="room-code-actions">
          <button class="lobby-button lobby-button-secondary" type="button" @click="copyRoomCode">
            Copy room code
          </button>
          <button class="lobby-button lobby-button-secondary" type="button" @click="copyRoomLink">
            Copy room link
          </button>
          <button class="lobby-button lobby-button-danger" type="button" @click="leaveRoom">
            Leave room
          </button>
        </div>
      </div>

      <div v-if="showOnlineAuthPrompt" class="auth-room-card">
        <p class="auth-room-title">Online match locked</p>
        <p class="auth-room-description">
          Log in or create an account to join room <strong>{{ roomId }}</strong>.
        </p>
        <div class="auth-room-actions">
          <button class="lobby-button" type="button" @click="goToLogin">
            Log in
          </button>
          <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">
            Sign up
          </button>
        </div>
      </div>
      <template v-else>
        <div class="status-bar">
          <div class="status-item">
            <span class="status-label">Mode</span>
            <span>{{ isOnlineMode ? 'Online' : 'Local' }}</span>
          </div>
          <div v-if="isOnlineMode" class="status-item">
            <span class="status-label">Status</span>
            <span>{{ statusLabel }}</span>
          </div>
          <div v-if="isOnlineMode && onlineSnapshot.playerNumber" class="status-item">
            <span class="status-label">Player</span>
            <span>{{ onlineSnapshot.playerNumber }}</span>
          </div>
        </div>

        <div v-if="isOnlineMode" class="room-panel">
          <div class="room-panel-copy">
            <p class="room-panel-title">{{ onlinePanelTitle }}</p>
            <p class="room-panel-description">{{ onlinePanelDescription }}</p>
          </div>
        </div>

        <canvas ref="canvasRef" class="game-canvas" />

        <div v-if="isOnlineMode && onlineSnapshot.errorMessage" class="notice notice-error">
          {{ onlineSnapshot.errorMessage }}
        </div>

        <div v-if="isOnlineMode && matchEndMessage" class="notice">
          {{ matchEndMessage }}
        </div>

        <div v-if="isOnlineMode && onlineSnapshot.infoMessage" class="notice">
          {{ onlineSnapshot.infoMessage }}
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
            <span v-else><kbd>R</kbd> restart</span>
          </div>
        </div>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { LocalGame } from '../../game/LocalGame'
import { OnlineGame, type OnlineGameSnapshot } from '../../game/OnlineGame'
import { DEFAULT_GAME_SETTINGS, type GameCustomizationSettings } from '../../game/settings'
import { apiCreateGameRoom, apiGetGameSettings, apiSaveGameSettings } from '@/services/game'
import { useUserStore } from '@/stores/user'

definePageMeta({ layout: false })

type RunningGame = {
  stop: () => void
}

const canvasRef = ref<HTMLCanvasElement | null>(null)
const route = useRoute()
const router = useRouter()
const toast = useToast()
const userStore = useUserStore()
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')
const roomDraft = ref('')
const showJoinRoomInput = ref(false)
const showCustomizationPanel = ref(false)
const isLoadingGameSettings = ref(false)
const isSavingGameSettings = ref(false)
const gameSettings = ref<GameCustomizationSettings>({ ...DEFAULT_GAME_SETTINGS })
const savedGameSettings = ref<GameCustomizationSettings>({ ...DEFAULT_GAME_SETTINGS })

const roomId = computed(() => {
  const value = route.query.room
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : null
})

const isLocalMode = computed(() => route.query.mode === 'local')
const isOnlineMode = computed(() => roomId.value !== null)
const showLobby = computed(() => !isLocalMode.value && !isOnlineMode.value)
const isLoggedIn = computed(() => Boolean(userStore.getToken))
const ROOM_CODE_PATTERN = /^[A-Z0-9]{4}$/
const canJoinRoom = computed(() => ROOM_CODE_PATTERN.test(roomDraft.value) && isLoggedIn.value)
const authRedirectPath = computed(() => route.fullPath || '/game')
const showOnlineAuthPrompt = computed(() => isOnlineMode.value && onlineSnapshot.value.errorCode === 'AUTH_REQUIRED')
const hasUnsavedGameSettings = computed(() =>
  JSON.stringify(gameSettings.value) !== JSON.stringify(savedGameSettings.value)
)

const onlineSnapshot = ref<OnlineGameSnapshot>({
  connectionState: 'connecting',
  roomId: '',
  playerNumber: null,
  connectedPlayers: 0,
  resumed: false,
  gameState: null,
  score: [0, 0],
  errorCode: null,
  errorMessage: null,
  infoMessage: null,
  matchEndReason: null
})

const statusLabel = computed(() => {
  switch (onlineSnapshot.value.connectionState) {
    case 'connecting':
      return 'Connecting'
    case 'waiting':
      return 'Waiting'
    case 'ready':
      return 'Ready'
    case 'playing':
      return 'Playing'
    case 'disconnected':
      return 'Disconnected'
    case 'finished':
      return 'Finished'
    case 'error':
      return 'Error'
  }
})

const onlinePanelTitle = computed(() => {
  switch (onlineSnapshot.value.connectionState) {
    case 'connecting':
      return 'Connecting to room'
    case 'waiting':
      return 'Waiting room'
    case 'ready':
      return 'Room ready'
    case 'playing':
      return 'Match in progress'
    case 'disconnected':
      return 'Reconnect grace period'
    case 'finished':
      return 'Match finished'
    case 'error':
      return 'Connection error'
  }
})

const onlinePanelDescription = computed(() => {
  switch (onlineSnapshot.value.connectionState) {
    case 'connecting':
      return 'Opening the WebSocket and sending the connect handshake.'
    case 'waiting':
      return 'Waiting for a second player to join this room.'
    case 'ready':
      return 'Both players are connected. Match is starting.'
    case 'playing':
      return 'Server-authoritative match is live.'
    case 'disconnected':
      return 'Waiting for the disconnected player to resume within the grace period.'
    case 'finished':
      return 'The room stays open until you leave it.'
    case 'error':
      return onlineSnapshot.value.errorMessage || 'The socket flow failed.'
  }
})

const matchEndMessage = computed(() => {
  switch (onlineSnapshot.value.matchEndReason) {
    case 'score':
      return 'Match finished.'
    case 'left_match':
      return 'Match finished: opponent left the match.'
    case 'disconnect_timeout':
      return 'Match finished: opponent did not reconnect in time.'
    default:
      return null
  }
})

let game: RunningGame | null = null

function cloneGameSettings(settings: GameCustomizationSettings): GameCustomizationSettings {
  return { ...settings }
}

function applyGameSettings(settings: GameCustomizationSettings) {
  gameSettings.value = cloneGameSettings(settings)
}

async function loadGameSettings() {
  if (!userStore.getToken) {
    savedGameSettings.value = cloneGameSettings(DEFAULT_GAME_SETTINGS)
    applyGameSettings(DEFAULT_GAME_SETTINGS)
    return
  }

  isLoadingGameSettings.value = true
  try {
    const settings = await apiGetGameSettings(userStore.getToken)
    savedGameSettings.value = cloneGameSettings(settings)
    applyGameSettings(settings)
  } catch (error) {
    savedGameSettings.value = cloneGameSettings(DEFAULT_GAME_SETTINGS)
    applyGameSettings(DEFAULT_GAME_SETTINGS)
    toast.add({
      title: 'Settings unavailable',
      description: error instanceof Error ? error.message : 'Using default game settings.',
      color: 'warning',
      duration: 4000
    })
  } finally {
    isLoadingGameSettings.value = false
  }
}

function resetGameSettingsForm() {
  applyGameSettings(DEFAULT_GAME_SETTINGS)
}

function toggleCustomizationPanel() {
  if (showCustomizationPanel.value) {
    closeCustomizationPanel()
    return
  }
  showCustomizationPanel.value = true
}

function closeCustomizationPanel() {
  applyGameSettings(savedGameSettings.value)
  showCustomizationPanel.value = false
}

async function saveGameSettings() {
  if (!userStore.getToken) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before saving game settings.',
      color: 'warning',
      duration: 5000
    })
    return
  }

  isSavingGameSettings.value = true
  try {
    const saved = await apiSaveGameSettings(userStore.getToken, gameSettings.value)
    savedGameSettings.value = cloneGameSettings(saved)
    applyGameSettings(saved)
    toast.add({
      title: 'Settings saved',
      description: 'Customization changes will apply to local games and newly created online rooms.',
      color: 'success',
      duration: 4000
    })
    closeCustomizationPanel()
  } catch (error) {
    toast.add({
      title: 'Save failed',
      description: error instanceof Error ? error.message : 'Could not save game settings.',
      color: 'error',
      duration: 6000
    })
  } finally {
    isSavingGameSettings.value = false
  }
}

function resetOnlineSnapshot(nextRoomId: string | null) {
  onlineSnapshot.value = {
    connectionState: 'connecting',
    roomId: nextRoomId ?? '',
    playerNumber: null,
    connectedPlayers: 0,
    resumed: false,
    gameState: null,
    score: [0, 0],
    errorCode: null,
    errorMessage: null,
    infoMessage: null,
    matchEndReason: null
  }
}

function stopGame() {
  game?.stop()
  game = null
}

function resetLobbyState() {
  roomDraft.value = ''
  showJoinRoomInput.value = false
}

async function mountGame() {
  stopGame()

  if (showLobby.value) {
    return
  }

  await nextTick()
  if (!canvasRef.value) return

  const nextRoomId = roomId.value
  if (!nextRoomId) {
    const localGame = new LocalGame(
      canvasRef.value,
      savedGameSettings.value
    )
    game = localGame
    localGame.start()
    return
  }

  resetOnlineSnapshot(nextRoomId)

  if (!userStore.getToken) {
    onlineSnapshot.value = {
      ...onlineSnapshot.value,
      connectionState: 'error',
      errorCode: 'AUTH_REQUIRED',
      errorMessage: 'Login required for online mode.',
      infoMessage: null
    }
    return
  }

  const onlineGame = new OnlineGame({
    canvas: canvasRef.value,
    roomId: nextRoomId,
    token: userStore.getToken,
    onUpdate: (snapshot) => {
      onlineSnapshot.value = snapshot
    }
  })
  game = onlineGame
  onlineGame.start()
}

function normalizeRoomCode(value: string): string {
  return value
    .toUpperCase()
    .replace(/[^A-Z0-9]/g, '')
    .slice(0, 4)
}

function onRoomInput(event: Event) {
  const target = event.target as HTMLInputElement
  const normalized = normalizeRoomCode(target.value)
  roomDraft.value = normalized
  if (target.value !== normalized) {
    target.value = normalized
  }
}

async function startLocalGame() {
  await router.push({ path: '/game', query: { mode: 'local' } })
}

function openJoinRoom() {
  showJoinRoomInput.value = true
}

function cancelJoinRoom() {
  resetLobbyState()
}

async function createRoom() {
  if (!isLoggedIn.value || !userStore.getToken) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before creating an online room.',
      color: 'warning'
    })
    return
  }

  try {
    const result = await apiCreateGameRoom(userStore.getToken)
    roomDraft.value = result.roomCode

    toast.add({
      title: result.created ? 'Room created' : 'Open room reused',
      description: `Room ${result.roomCode}`,
      color: 'success',
      duration: 3000
    })

    await router.push({
      path: '/game',
      query: { room: result.roomCode }
    })
  } catch (error) {
    toast.add({
      title: 'Room creation failed',
      description: error instanceof Error ? error.message : 'Could not create room.',
      color: 'error',
      duration: 6000
    })
  }
}

async function joinOnlineRoom() {
  const nextRoomId = normalizeRoomCode(roomDraft.value)
  roomDraft.value = nextRoomId
  if (!ROOM_CODE_PATTERN.test(nextRoomId)) {
    toast.add({
      title: 'Invalid room code',
      description: 'Room code must be 4 uppercase letters or numbers.',
      color: 'warning',
      duration: 4000
    })
    return
  }

  if (!isLoggedIn.value) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before joining an online room.',
      color: 'warning',
      duration: 5000
    })
    return
  }

  await router.push({
    path: '/game',
    query: { room: nextRoomId }
  })
}

async function leaveRoom() {
  await router.push({ path: '/game' })
}

async function goToLogin() {
  await router.push({
    path: '/login',
    query: { redirect: authRedirectPath.value }
  })
}

async function goToSignup() {
  await router.push({
    path: '/signup',
    query: { redirect: authRedirectPath.value }
  })
}

async function copyToClipboard(value: string, successTitle: string) {
  try {
    await navigator.clipboard.writeText(value)
    toast.add({
      title: successTitle,
      description: value,
      color: 'success',
      duration: 2500
    })
  } catch {
    toast.add({
      title: 'Copy failed',
      description: 'Clipboard access is unavailable in this browser or context.',
      color: 'error',
      duration: 5000
    })
  }
}

async function copyRoomLink() {
  if (!roomId.value) return
  const roomUrl = `${window.location.origin}/game?room=${encodeURIComponent(roomId.value)}`
  await copyToClipboard(roomUrl, 'Room link copied')
}

async function copyRoomCode() {
  if (!roomId.value) return
  await copyToClipboard(roomId.value, 'Room code copied')
}

onMounted(() => {
  void (async () => {
    await userStore.setTokenRetrieveProfile()
    await loadGameSettings()
    await mountGame()
  })()
})

onUnmounted(() => {
  stopGame()
})

watch(roomId, () => {
  if (showLobby.value) {
    resetLobbyState()
  }
  void mountGame()
})

watch(isLocalMode, () => {
  if (showLobby.value) {
    resetLobbyState()
  }
  void mountGame()
})
</script>

<style scoped>
/* Full-page dark background */
.game-page {
  --page-bg: #f6f8fc;
  --surface-border: #d8deec;
  --surface-border-strong: #ccd6e4;
  --surface-border-accent: #d2d9e8;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --surface-bg-strong: rgba(244, 247, 252, 0.98);
  --surface-gradient: linear-gradient(180deg, rgba(237, 242, 255, 0.96) 0%, rgba(255, 255, 255, 0.96) 100%);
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
  --warning-text: #b54708;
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
  --surface-gradient: linear-gradient(180deg, rgba(20, 20, 34, 0.96) 0%, rgba(10, 10, 18, 0.96) 100%);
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
  --status-label-text: #4a4a70;
  --notice-text: #9b9bc7;
  --error-text: #ff8d8d;
  --warning-text: #ffd089;
  --controls-text: #404060;
  --controls-label-text: #2a2a4a;
  --popup-shadow: 0 14px 40px rgba(0, 0, 0, 0.45);
  --backdrop-bg: rgba(2, 6, 23, 0.36);
}

.lobby-card {
  position: relative;
  width: min(720px, 100%);
  padding: 28px;
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  background: var(--surface-bg);
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: var(--text-body);
  font-family: monospace;
}

.lobby-header h1 {
  margin: 8px 0;
  font-size: 28px;
  color: var(--text-heading);
}

.lobby-eyebrow {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
  color: var(--text-subtle);
}

.lobby-description {
  margin: 0;
  color: var(--text-body);
  line-height: 1.5;
}

.lobby-help-link {
  display: inline-flex;
  margin-top: 0.85rem;
  color: var(--text-link);
  font-weight: 600;
  text-decoration: none;
}

.lobby-help-link:hover {
  color: var(--text-link-hover);
  text-decoration: underline;
}

.lobby-section {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 16px;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  background: var(--surface-bg-soft);
}

.lobby-section-copy p {
  margin: 6px 0 0;
  color: var(--text-body);
  line-height: 1.5;
}

.lobby-room-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.settings-panel {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.settings-backdrop {
  position: absolute;
  inset: 0;
  border-radius: 12px;
  background: var(--backdrop-bg);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  z-index: 2;
}

.settings-popover {
  position: absolute;
  left: 50%;
  top: 50%;
  width: min(560px, calc(100% - 56px));
  padding: 18px;
  border: 1px solid var(--surface-border-strong);
  border-radius: 12px;
  background: var(--surface-bg-strong);
  box-shadow: var(--popup-shadow);
  transform: translate(-50%, -50%);
  z-index: 4;
}

.settings-popover-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
}

.settings-popover-title {
  margin: 0;
  color: var(--text-heading);
  font-size: 18px;
}

.settings-popover-copy {
  margin: 6px 0 0;
  color: var(--text-body);
  line-height: 1.5;
}

.lobby-header-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.settings-close,
.settings-toggle {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--control-border);
  border-radius: 8px;
  background: var(--control-bg);
  color: var(--control-text);
  cursor: pointer;
  font-family: monospace;
}

.settings-close {
  padding: 6px;
  flex-shrink: 0;
}

.settings-toggle {
  width: 34px;
  height: 34px;
  flex-shrink: 0;
}

.settings-close:hover,
.settings-toggle:hover {
  background: var(--button-hover);
}

.settings-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 12px;
}

.settings-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border: 1px solid var(--surface-border);
  border-radius: 8px;
  background: var(--surface-bg);
}

.settings-label {
  color: var(--notice-text);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.settings-range {
  width: 100%;
}

.settings-value {
  color: var(--button-text);
  font-size: 14px;
}

.settings-field-color {
  justify-content: space-between;
}

.settings-color-row {
  display: flex;
  align-items: center;
  gap: 10px;
}

.settings-color-input {
  width: 48px;
  height: 36px;
  padding: 0;
  border: 1px solid var(--control-border);
  border-radius: 6px;
  background: transparent;
}

.settings-color-code {
  color: var(--control-text);
  font-family: monospace;
  font-size: 13px;
}

.settings-preview {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.settings-preview-canvas {
  position: relative;
  width: 100%;
  height: 120px;
  border: 1px solid;
  border-radius: 10px;
  overflow: hidden;
}

.settings-preview-line {
  position: absolute;
  top: 0;
  bottom: 0;
  left: 50%;
  width: 2px;
  transform: translateX(-50%);
  opacity: 0.7;
}

.settings-preview-paddle {
  position: absolute;
  width: 12px;
  height: 42px;
  top: 50%;
  transform: translateY(-50%);
  border-radius: 4px;
}

.settings-preview-paddle-left {
  left: 20px;
}

.settings-preview-paddle-right {
  right: 20px;
}

.settings-preview-ball {
  position: absolute;
  width: 16px;
  height: 16px;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  border-radius: 999px;
}

.lobby-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}

.settings-actions {
  justify-content: flex-end;
}

.lobby-input {
  width: 100%;
  padding: 12px 14px;
  border: 1px solid var(--control-border);
  border-radius: 8px;
  background: var(--control-bg);
  color: var(--text-heading);
  font-family: monospace;
  font-size: 14px;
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

.lobby-button:hover {
  background: var(--button-hover);
}

.lobby-button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

.lobby-button-secondary {
  background: transparent;
}

.lobby-button-danger {
  border-color: var(--danger-border);
  background: var(--danger-bg);
  color: var(--danger-text);
}

.lobby-button-danger:hover {
  background: var(--danger-bg-hover);
}

.room-code-banner {
  width: min(800px, 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 16px 18px;
  border: 1px solid var(--surface-border-accent);
  border-radius: 10px;
  background: var(--surface-gradient);
  color: var(--text-heading);
  font-family: monospace;
}

.room-code-value {
  font-size: 28px;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: var(--text-heading);
}

.room-code-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 8px;
}

.auth-room-card {
  width: min(640px, 100%);
  padding: 22px 24px;
  border: 1px solid var(--surface-border-strong);
  border-radius: 10px;
  background: var(--surface-bg);
  color: var(--text-body);
  font-family: monospace;
  text-align: center;
}

.auth-room-title {
  margin: 0 0 8px;
  color: var(--text-heading);
  font-size: 18px;
}

.auth-room-description {
  margin: 0;
  color: var(--text-body);
  line-height: 1.5;
}

.auth-room-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 16px;
}

.status-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 12px;
  color: var(--status-muted);
  font-family: monospace;
  font-size: 12px;
}

.status-item {
  display: flex;
  gap: 8px;
  padding: 8px 10px;
  border: 1px solid var(--surface-border);
  border-radius: 6px;
  background: var(--surface-bg);
}

.status-label {
  color: var(--status-label-text);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.room-panel {
  width: min(800px, 100%);
  padding: 14px 16px;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  background: var(--surface-bg);
  display: flex;
  justify-content: center;
  gap: 16px;
  color: var(--text-body);
  font-family: monospace;
  text-align: center;
}

.room-panel-title {
  margin: 0 0 6px;
  color: var(--text-heading);
  font-size: 15px;
}

.room-panel-description {
  margin: 0;
  color: var(--text-body);
  line-height: 1.5;
}

/* Canvas border to visually frame the play area */
.game-canvas {
  display: block;
  border: 1px solid var(--surface-border);
  border-radius: 6px;
  /*
    Width/height in CSS px are set by Renderer via canvas.style.width/height.
    Do NOT override those here — it would conflict with the DPR scaling.
  */
}

.notice {
  color: var(--notice-text);
  font-family: monospace;
  font-size: 13px;
}

.notice-error {
  color: var(--error-text);
}

.notice-warning {
  color: var(--warning-text);
}

/* Controls hint row */
.controls {
  display: flex;
  align-items: center;
  gap: 20px;
  color: var(--controls-text);
  font-family: monospace;
  font-size: 13px;
  user-select: none;
}

.controls-group {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.controls-label {
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--controls-label-text);
}

.controls-separator {
  width: 1px;
  height: 32px;
  background: var(--button-hover);
}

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

@media (max-width: 768px) {
  .settings-popover {
    width: min(560px, calc(100% - 32px));
  }

  .room-panel {
    flex-direction: column;
  }

  .controls {
    flex-direction: column;
  }

  .controls-separator {
    width: 100%;
    height: 1px;
  }
}
</style>
