<template>
  <div class="subview-body">
    <p class="subview-title">Local</p>
    <p class="subview-tldr">
      Player 1 (left) &nbsp;·&nbsp; <kbd>W</kbd> up &nbsp; <kbd>S</kbd> down<br>
      Player 2 (right) &nbsp;·&nbsp; <kbd>↑</kbd> up &nbsp; <kbd>↓</kbd> down<br>
      First to 11 wins
    </p>
    <NuxtLink class="subview-readmore" to="/how-to-play?back=/game?lobby=local">Read more ↗</NuxtLink>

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

    <button class="lobby-button lobby-cta" type="button" @click="$emit('start')">
      Start
    </button>
  </div>
</template>

<script setup lang="ts">
import type { GameCustomizationSettings } from '../../game/settings'

defineProps<{
  settings: GameCustomizationSettings
  isLoggedIn: boolean
  isLoading: boolean
  isSaving: boolean
  hasUnsaved: boolean
}>()

defineEmits<{
  'update:settings': [GameCustomizationSettings]
  reset: []
  save: []
  start: []
}>()

const panelOpen = defineModel<boolean>('panelOpen', { default: false })
</script>

<style scoped>
.subview-body { display: flex; flex-direction: column; gap: 14px; }
.subview-title { margin: 0; font-size: 20px; color: var(--text-heading); }
.subview-tldr  { margin: 0; color: var(--text-body); font-size: 13px; line-height: 1.7; }

.subview-readmore {
  display: inline-flex;
  align-self: flex-start;
  color: var(--text-link);
  font-size: 13px;
  text-decoration: none;
}

.subview-readmore:hover { color: var(--text-link-hover); text-decoration: underline; }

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

.lobby-button:hover { background: var(--button-hover); }
.lobby-cta { align-self: flex-end; padding: 11px 22px; font-size: 14px; }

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
</style>
