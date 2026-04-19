<template>
  <div class="game-page">
    <div v-if="showLobby" class="lobby-card">
      <div class="lobby-header">
        <p class="lobby-eyebrow">Game Lobby</p>
        <h1>Choose how you want to play</h1>
        <p class="lobby-description">
          Start a local match on this machine or join an online room with another player.
        </p>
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
      <div v-if="roomId" class="room-code-banner">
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
import { apiCreateGameRoom, apiGetGameSettings } from '@/services/game'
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
const roomDraft = ref('')
const showJoinRoomInput = ref(false)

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
    let localGameSettings: GameCustomizationSettings | undefined
    if (userStore.getToken) {
      try {
        localGameSettings = await apiGetGameSettings(userStore.getToken)
      } catch (error) {
        toast.add({
          title: 'Settings unavailable',
          description: error instanceof Error ? error.message : 'Using default game settings.',
          color: 'warning'
        })
      }
    }
    const localGame = new LocalGame(
      canvasRef.value,
      localGameSettings ?? DEFAULT_GAME_SETTINGS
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
      color: 'success'
    })

    await router.push({
      path: '/game',
      query: { room: result.roomCode }
    })
  } catch (error) {
    toast.add({
      title: 'Room creation failed',
      description: error instanceof Error ? error.message : 'Could not create room.',
      color: 'error'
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
      color: 'warning'
    })
    return
  }

  if (!isLoggedIn.value) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before joining an online room.',
      color: 'warning'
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
      color: 'success'
    })
  } catch {
    toast.add({
      title: 'Copy failed',
      description: 'Clipboard access is unavailable in this browser or context.',
      color: 'error'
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
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: #05050a;
  gap: 20px;
  padding: 16px;
  box-sizing: border-box;
}

.lobby-card {
  width: min(720px, 100%);
  padding: 28px;
  border: 1px solid #1a1a2e;
  border-radius: 12px;
  background: rgba(12, 12, 20, 0.92);
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: #c8c8e8;
  font-family: monospace;
}

.lobby-header h1 {
  margin: 8px 0;
  font-size: 28px;
  color: #f4f4ff;
}

.lobby-eyebrow {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
  color: #6e6ea0;
}

.lobby-description {
  margin: 0;
  color: #8f8fb5;
  line-height: 1.5;
}

.lobby-section {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 16px;
  border: 1px solid #1a1a2e;
  border-radius: 10px;
  background: rgba(8, 8, 14, 0.85);
}

.lobby-section-copy p {
  margin: 6px 0 0;
  color: #8f8fb5;
  line-height: 1.5;
}

.lobby-room-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.lobby-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
}

.lobby-input {
  width: 100%;
  padding: 12px 14px;
  border: 1px solid #252540;
  border-radius: 8px;
  background: #111120;
  color: #e0e0f0;
  font-family: monospace;
  font-size: 14px;
}

.lobby-button {
  position: relative;
  overflow: hidden;
  padding: 10px 14px;
  border: 1px solid #2e2e56;
  border-radius: 8px;
  background: #1d1d38;
  color: #f0f0ff;
  font-family: monospace;
  font-size: 13px;
  cursor: pointer;
}

.lobby-button:hover {
  background: #26264a;
}

.lobby-button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

.lobby-button-secondary {
  background: transparent;
}

.lobby-button-danger {
  border-color: #74313c;
  background: #2b1318;
  color: #ffdbe0;
}

.lobby-button-danger:hover {
  background: #38171e;
}

.room-code-banner {
  width: min(800px, 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 16px 18px;
  border: 1px solid #272749;
  border-radius: 10px;
  background: linear-gradient(180deg, rgba(20, 20, 34, 0.96) 0%, rgba(10, 10, 18, 0.96) 100%);
  color: #f4f4ff;
  font-family: monospace;
}

.room-code-value {
  font-size: 28px;
  font-weight: 700;
  letter-spacing: 0.2em;
  color: #f4f4ff;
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
  border: 1px solid #2a2a4a;
  border-radius: 10px;
  background: rgba(12, 12, 20, 0.92);
  color: #c8c8e8;
  font-family: monospace;
  text-align: center;
}

.auth-room-title {
  margin: 0 0 8px;
  color: #f4f4ff;
  font-size: 18px;
}

.auth-room-description {
  margin: 0;
  color: #8f8fb5;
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
  color: #7d7da8;
  font-family: monospace;
  font-size: 12px;
}

.status-item {
  display: flex;
  gap: 8px;
  padding: 8px 10px;
  border: 1px solid #1a1a2e;
  border-radius: 6px;
  background: rgba(12, 12, 20, 0.9);
}

.status-label {
  color: #4a4a70;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.room-panel {
  width: min(800px, 100%);
  padding: 14px 16px;
  border: 1px solid #1a1a2e;
  border-radius: 10px;
  background: rgba(12, 12, 20, 0.92);
  display: flex;
  justify-content: center;
  gap: 16px;
  color: #c8c8e8;
  font-family: monospace;
  text-align: center;
}

.room-panel-title {
  margin: 0 0 6px;
  color: #f4f4ff;
  font-size: 15px;
}

.room-panel-description {
  margin: 0;
  color: #8f8fb5;
  line-height: 1.5;
}

/* Canvas border to visually frame the play area */
.game-canvas {
  display: block;
  border: 1px solid #1a1a2e;
  border-radius: 6px;
  /*
    Width/height in CSS px are set by Renderer via canvas.style.width/height.
    Do NOT override those here — it would conflict with the DPR scaling.
  */
}

.notice {
  color: #9b9bc7;
  font-family: monospace;
  font-size: 13px;
}

.notice-error {
  color: #ff8d8d;
}

.notice-warning {
  color: #ffd089;
}

/* Controls hint row */
.controls {
  display: flex;
  align-items: center;
  gap: 20px;
  color: #404060;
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
  color: #2a2a4a;
}

.controls-separator {
  width: 1px;
  height: 32px;
  background: #1a1a2e;
}

kbd {
  display: inline-block;
  background: #111120;
  border: 1px solid #252540;
  border-bottom-width: 2px;
  border-radius: 4px;
  padding: 1px 6px;
  font-size: 12px;
  font-family: monospace;
  color: #7070a0;
  line-height: 1.6;
}

@media (max-width: 768px) {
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
