<template>
  <div class="game-page">
    <div class="status-bar">
      <div class="status-item">
        <span class="status-label">Mode</span>
        <span>{{ isOnlineMode ? 'Online' : 'Local' }}</span>
      </div>
      <div v-if="roomId" class="status-item">
        <span class="status-label">Room</span>
        <span>{{ roomId }}</span>
      </div>
      <div v-if="isOnlineMode" class="status-item">
        <span class="status-label">Status</span>
        <span>{{ statusLabel }}</span>
      </div>
      <div v-if="isOnlineMode && onlineSnapshot.playerNumber" class="status-item">
        <span class="status-label">Player</span>
        <span>{{ onlineSnapshot.playerNumber }}</span>
      </div>
      <div v-if="isOnlineMode" class="status-item">
        <span class="status-label">Score</span>
        <span>{{ onlineSnapshot.score[0] }} - {{ onlineSnapshot.score[1] }}</span>
      </div>
    </div>

    <canvas ref="canvasRef" class="game-canvas" />

    <div v-if="isOnlineMode && onlineSnapshot.errorMessage" class="notice notice-error">
      {{ onlineSnapshot.errorMessage }}
    </div>

    <div v-if="isOnlineMode && matchEndMessage" class="notice">
      {{ matchEndMessage }}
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
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { LocalGame } from '../../game/LocalGame'
import { OnlineGame, type OnlineGameSnapshot } from '../../game/OnlineGame'
import { useUserStore } from '@/stores/user'

definePageMeta({ layout: false })

type RunningGame = {
  stop: () => void
}

const canvasRef = ref<HTMLCanvasElement | null>(null)
const route = useRoute()
const userStore = useUserStore()

const roomId = computed(() => {
  const value = route.query.room
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : null
})

const isOnlineMode = computed(() => roomId.value !== null)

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
  matchEndReason: null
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
    matchEndReason: null
  }
}

function stopGame() {
  game?.stop()
  game = null
}

async function mountGame() {
  stopGame()

  if (!canvasRef.value) return

  const nextRoomId = roomId.value
  if (!nextRoomId) {
    const localGame = new LocalGame(canvasRef.value)
    game = localGame
    localGame.start()
    return
  }

  await userStore.setTokenRetrieveProfile()
  resetOnlineSnapshot(nextRoomId)

  if (!userStore.getToken) {
    onlineSnapshot.value = {
      ...onlineSnapshot.value,
      connectionState: 'error',
      errorCode: 'AUTH_REQUIRED',
      errorMessage: 'Login required for online mode.'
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

onMounted(() => {
  void mountGame()
})

onUnmounted(() => {
  stopGame()
})

watch(roomId, () => {
  if (!canvasRef.value) return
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
</style>
