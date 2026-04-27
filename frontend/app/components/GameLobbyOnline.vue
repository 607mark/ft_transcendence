<template>
  <!-- not logged in -->
  <template v-if="!isLoggedIn">
    <div class="subview-body">
      <p class="subview-title">Online</p>
      <p class="subview-tldr">Online matches require an account.</p>
      <div class="lobby-actions">
        <button class="lobby-button" type="button" @click="goToLogin">Log in</button>
        <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">Sign up</button>
      </div>
    </div>
  </template>

  <!-- choose: host or join -->
  <template v-else-if="step === 'choose'">
    <div class="subview-body">
      <p class="subview-title">Online</p>
      <div class="mode-tiles mode-tiles-sm">
        <button class="mode-tile" type="button" @click="$emit('update:step', 'host')">
          <span class="mode-tile-label">Host</span>
          <span class="mode-tile-hint">Create a room</span>
        </button>
        <button class="mode-tile" type="button" @click="$emit('update:step', 'join')">
          <span class="mode-tile-label">Join</span>
          <span class="mode-tile-hint">Enter room code</span>
        </button>
      </div>
    </div>
  </template>

  <!-- host -->
  <template v-else-if="step === 'host'">
    <div class="subview-body">
      <p class="subview-title">Host</p>
      <p class="subview-tldr">
        <kbd>W</kbd> / <kbd>S</kbd> or <kbd>↑</kbd> / <kbd>↓</kbd> to move &nbsp;·&nbsp; First to 11 wins
      </p>
      <NuxtLink class="subview-readmore" to="/how-to-play?back=/game?lobby=online-host">Read more ↗</NuxtLink>

      <GameCustomizationPanel
        v-model:open="panelOpen"
        :settings="settings"
        :is-logged-in="isLoggedIn"
        :is-loading="isLoading"
        :is-saving="isSaving"
        :has-unsaved="hasUnsaved"
        @update:settings="$emit('update:settings', $event)"
        @reset="$emit('reset')"
        @save="$emit('save')"
      />

      <button class="lobby-button lobby-cta" type="button" @click="handleCreateRoom">
        Host room
      </button>
    </div>
  </template>

  <!-- join -->
  <template v-else-if="step === 'join'">
    <div class="subview-body">
      <p class="subview-title">Join</p>
      <p class="subview-tldr">
        <kbd>W</kbd> / <kbd>S</kbd> or <kbd>↑</kbd> / <kbd>↓</kbd> to move &nbsp;·&nbsp; First to 11 wins
      </p>
      <NuxtLink class="subview-readmore" to="/how-to-play?back=/game?lobby=online-join">Read more ↗</NuxtLink>

      <p class="subview-note">Game settings are controlled by the host when creating the room.</p>

      <div class="lobby-room-form">
        <input
          v-model="roomDraft"
          class="lobby-input"
          type="text"
          placeholder="AB12"
          maxlength="4"
          autocapitalize="characters"
          @input="onRoomInput"
          @keyup.enter="handleJoinRoom"
        >
        <button class="lobby-button lobby-cta" type="button" :disabled="!canJoin" @click="handleJoinRoom">
          Join room
        </button>
      </div>
    </div>
  </template>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { apiCreateGameRoom } from '@/services/game'
import type { GameCustomizationSettings } from '../../game/settings'

const props = defineProps<{
  step: 'choose' | 'host' | 'join'
  isLoggedIn: boolean
  authToken: string
  settings: GameCustomizationSettings
  isLoading: boolean
  isSaving: boolean
  hasUnsaved: boolean
}>()

const emit = defineEmits<{
  'update:step': ['choose' | 'host' | 'join']
  'update:settings': [GameCustomizationSettings]
  reset: []
  save: []
}>()

const panelOpen = defineModel<boolean>('panelOpen', { default: false })

const router = useRouter()
const toast = useAppToast()

const roomDraft = ref('')
const ROOM_CODE_PATTERN = /^[A-Z0-9]{4}$/
const canJoin = computed(() => ROOM_CODE_PATTERN.test(roomDraft.value) && props.isLoggedIn)

function normalizeRoomCode(value: string): string {
  return value.toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 4)
}

function onRoomInput(event: Event) {
  const target = event.target as HTMLInputElement
  const normalized = normalizeRoomCode(target.value)
  roomDraft.value = normalized
  if (target.value !== normalized) target.value = normalized
}

async function handleCreateRoom() {
  if (!props.authToken) {
    toast.add({ title: 'Login required', description: 'You need to log in before creating an online room.', color: 'warning' })
    return
  }
  try {
    const result = await apiCreateGameRoom(props.authToken)
    toast.add({
      title: result.created ? 'Room created' : 'Open room reused',
      description: `Room ${result.roomCode}`,
      color: 'success',
      duration: 3000,
    })
    await router.push({ path: '/game', query: { room: result.roomCode } })
  } catch (error) {
    toast.add({
      title: 'Room creation failed',
      description: error instanceof Error ? error.message : 'Could not create room.',
      color: 'error',
      duration: 6000,
    })
  }
}

async function handleJoinRoom() {
  const code = normalizeRoomCode(roomDraft.value)
  roomDraft.value = code
  if (!ROOM_CODE_PATTERN.test(code)) {
    toast.add({ title: 'Invalid room code', description: 'Room code must be 4 uppercase letters or numbers.', color: 'warning', duration: 4000 })
    return
  }
  if (!props.isLoggedIn) {
    toast.add({ title: 'Login required', description: 'You need to log in before joining an online room.', color: 'warning', duration: 5000 })
    return
  }
  await router.push({ path: '/game', query: { room: code } })
}

function redirectPath() {
  if (props.step === 'host') return '/game?lobby=online-host'
  if (props.step === 'join') return '/game?lobby=online-join'
  return '/game?lobby=online'
}

function goToLogin() { router.push({ path: '/login', query: { redirect: redirectPath() } }) }
function goToSignup() { router.push({ path: '/signup', query: { redirect: redirectPath() } }) }
</script>

<style scoped>
.subview-body { display: flex; flex-direction: column; gap: 14px; }
.subview-title { margin: 0; font-size: 20px; color: var(--text-heading); }
.subview-tldr  { margin: 0; color: var(--text-body); font-size: 13px; line-height: 1.7; }
.subview-note  { margin: 0; color: var(--text-subtle); font-size: 12px; font-style: italic; }

.subview-readmore {
  display: inline-flex;
  align-self: flex-start;
  color: var(--text-link);
  font-size: 13px;
  text-decoration: none;
}

.subview-readmore:hover { color: var(--text-link-hover); text-decoration: underline; }

.mode-tiles    { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.mode-tiles-sm { grid-template-columns: repeat(2, 1fr); }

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
.lobby-cta { align-self: flex-end; padding: 11px 22px; font-size: 14px; }

.lobby-actions      { display: flex; flex-wrap: wrap; gap: 10px; }
.lobby-room-form    { display: flex; flex-direction: column; gap: 12px; }

.lobby-input {
  width: 100%;
  padding: 12px 14px;
  border: 1px solid var(--control-border);
  border-radius: 8px;
  background: var(--control-bg);
  color: var(--text-heading);
  font-family: monospace;
  font-size: 14px;
  box-sizing: border-box;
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

@media (max-width: 480px) {
  .mode-tiles-sm { grid-template-columns: 1fr; }
}
</style>
