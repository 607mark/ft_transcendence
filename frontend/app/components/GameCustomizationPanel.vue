<template>
  <div class="custom-section">
    <button class="custom-toggle" type="button" @click="open = !open">
      <UIcon name="i-lucide-settings" style="width:14px;height:14px" />
      Customization
      <UIcon
        :name="open ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
        style="width:12px;height:12px;margin-left:auto"
      />
    </button>
    <Transition
      :css="false"
      @before-enter="beforeExpandEnter"
      @enter="onExpandEnter"
      @after-enter="afterExpandEnter"
      @before-leave="beforeExpandLeave"
      @leave="onExpandLeave"
      @after-leave="afterExpandLeave"
    >
      <div v-if="open" class="custom-panel">
        <p v-if="!isLoggedIn" class="custom-guest-note">
          Log in to save settings permanently. Changes apply to this session only.
        </p>
        <div class="settings-grid">
          <label class="settings-field">
            <span class="settings-label">Ball speed</span>
            <input
              :value="settings.ballSpeed"
              class="settings-range"
              type="range" min="150" max="600" step="10"
              @input="patch('ballSpeed', +($event.target as HTMLInputElement).value)"
            >
            <span class="settings-value">{{ settings.ballSpeed }}</span>
          </label>
          <label class="settings-field">
            <span class="settings-label">Paddle speed</span>
            <input
              :value="settings.paddleSpeed"
              class="settings-range"
              type="range" min="200" max="800" step="10"
              @input="patch('paddleSpeed', +($event.target as HTMLInputElement).value)"
            >
            <span class="settings-value">{{ settings.paddleSpeed }}</span>
          </label>
          <label class="settings-field settings-field-color">
            <span class="settings-label">Background</span>
            <div class="settings-color-row">
              <input
                :value="settings.backgroundColor"
                class="settings-color-input" type="color"
                @input="patch('backgroundColor', ($event.target as HTMLInputElement).value)"
              >
              <code class="settings-color-code">{{ settings.backgroundColor }}</code>
            </div>
          </label>
          <label class="settings-field settings-field-color">
            <span class="settings-label">Center line</span>
            <div class="settings-color-row">
              <input
                :value="settings.centerLineColor"
                class="settings-color-input" type="color"
                @input="patch('centerLineColor', ($event.target as HTMLInputElement).value)"
              >
              <code class="settings-color-code">{{ settings.centerLineColor }}</code>
            </div>
          </label>
          <label class="settings-field settings-field-color">
            <span class="settings-label">Paddle</span>
            <div class="settings-color-row">
              <input
                :value="settings.paddleColor"
                class="settings-color-input" type="color"
                @input="patch('paddleColor', ($event.target as HTMLInputElement).value)"
              >
              <code class="settings-color-code">{{ settings.paddleColor }}</code>
            </div>
          </label>
          <label class="settings-field settings-field-color">
            <span class="settings-label">Ball</span>
            <div class="settings-color-row">
              <input
                :value="settings.ballColor"
                class="settings-color-input" type="color"
                @input="patch('ballColor', ($event.target as HTMLInputElement).value)"
              >
              <code class="settings-color-code">{{ settings.ballColor }}</code>
            </div>
          </label>
        </div>
        <div class="settings-preview">
          <span class="status-label">Preview</span>
          <div
            class="settings-preview-canvas"
            :style="{ background: settings.backgroundColor, borderColor: settings.centerLineColor }"
          >
            <span class="settings-preview-line" :style="{ background: settings.centerLineColor }" />
            <span class="settings-preview-paddle settings-preview-paddle-left" :style="{ background: settings.paddleColor }" />
            <span class="settings-preview-paddle settings-preview-paddle-right" :style="{ background: settings.paddleColor }" />
            <span
              class="settings-preview-ball"
              :style="{ background: settings.ballColor, boxShadow: `0 0 14px ${settings.ballColor}` }"
            />
          </div>
        </div>
        <div class="custom-actions">
          <button
            class="lobby-button lobby-button-secondary"
            type="button"
            :disabled="isLoading || isSaving"
            @click="$emit('reset')"
          >
            Restore defaults
          </button>
          <button
            v-if="isLoggedIn"
            class="lobby-button"
            type="button"
            :disabled="isLoading || isSaving || !hasUnsaved"
            @click="$emit('save')"
          >
            {{ isSaving ? 'Saving…' : 'Save settings' }}
          </button>
        </div>
      </div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import type { GameCustomizationSettings } from '../../game/settings'
import { useExpandAnimation } from '@/composables/useExpandAnimation'

const props = defineProps<{
  settings: GameCustomizationSettings
  isLoggedIn: boolean
  isLoading: boolean
  isSaving: boolean
  hasUnsaved: boolean
}>()

const emit = defineEmits<{
  'update:settings': [GameCustomizationSettings]
  reset: []
  save: []
}>()

const open = defineModel<boolean>('open', { default: false })
const { beforeExpandEnter, onExpandEnter, afterExpandEnter, beforeExpandLeave, onExpandLeave, afterExpandLeave } = useExpandAnimation()

function patch<K extends keyof GameCustomizationSettings>(key: K, value: GameCustomizationSettings[K]) {
  emit('update:settings', { ...props.settings, [key]: value })
}
</script>

<style scoped>
.custom-section {
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  overflow: hidden;
}

.custom-toggle {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  padding: 11px 14px;
  border: none;
  background: var(--surface-bg-soft);
  color: var(--text-body);
  font-family: monospace;
  font-size: 13px;
  cursor: pointer;
  text-align: left;
}

.custom-toggle:hover { background: var(--button-hover); }

.custom-panel {
  padding: 16px;
  border-top: 1px solid var(--surface-border);
  background: var(--surface-bg);
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.custom-guest-note {
  margin: 0;
  color: var(--text-subtle);
  font-size: 12px;
  font-style: italic;
}

.custom-actions {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

.settings-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
  gap: 10px;
}

.settings-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border: 1px solid var(--surface-border);
  border-radius: 8px;
  background: var(--surface-bg-soft);
}

.settings-label {
  color: var(--notice-text);
  font-size: 12px;
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.settings-range { width: 100%; }

.settings-value {
  color: var(--button-text);
  font-size: 14px;
}

.settings-field-color { justify-content: space-between; }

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

.status-label {
  color: var(--status-label-text);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.settings-preview-canvas {
  position: relative;
  width: 100%;
  height: 100px;
  border: 1px solid;
  border-radius: 10px;
  overflow: hidden;
}

.settings-preview-line {
  position: absolute;
  top: 0; bottom: 0; left: 50%;
  width: 2px;
  transform: translateX(-50%);
  opacity: 0.7;
}

.settings-preview-paddle {
  position: absolute;
  width: 10px;
  height: 36px;
  top: 50%;
  transform: translateY(-50%);
  border-radius: 4px;
}

.settings-preview-paddle-left  { left: 16px; }
.settings-preview-paddle-right { right: 16px; }

.settings-preview-ball {
  position: absolute;
  width: 14px;
  height: 14px;
  left: 50%; top: 50%;
  transform: translate(-50%, -50%);
  border-radius: 999px;
}

/* shared button styles needed inside this component */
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
.lobby-button:disabled { cursor: not-allowed; opacity: 0.45; }
.lobby-button-secondary { background: transparent; }
</style>
