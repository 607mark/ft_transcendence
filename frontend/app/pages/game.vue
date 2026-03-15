<template>
  <div class="game-page">
    <canvas ref="canvasRef" class="game-canvas" />

    <div class="controls">
      <div class="controls-group">
        <span class="controls-label">Player 1</span>
        <span><kbd>W</kbd> up &nbsp; <kbd>S</kbd> down</span>
      </div>
      <div class="controls-separator" />
      <div class="controls-group">
        <span class="controls-label">Player 2</span>
        <span><kbd>↑</kbd> up &nbsp; <kbd>↓</kbd> down</span>
      </div>
      <div class="controls-separator" />
      <div class="controls-group">
        <span><kbd>R</kbd> restart</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { LocalGame } from '../../game/LocalGame'

definePageMeta({ layout: false })

const canvasRef = ref<HTMLCanvasElement | null>(null)
let game: LocalGame | null = null

onMounted(() => {
  if (!canvasRef.value) return
  game = new LocalGame(canvasRef.value)
  game.start()
})

onUnmounted(() => {
  game?.stop()
  game = null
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
