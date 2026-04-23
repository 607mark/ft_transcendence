<template>
  <div class="how-to-play-page" :class="{ 'how-to-play-page-dark': isDark }">
    <UPageHero
      :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
      title="How to Play"
      description="These are the implemented Pong rules used by local play, online rooms, and tournament matches."
    >
      <template #top>
        <HeroBackground />
      </template>
    </UPageHero>

    <UContainer class="py-8 sm:py-10">
      <div class="mb-4">
        <UButton
          icon="i-lucide-arrow-left"
          :label="howToPlayBackLabel"
          color="neutral"
          variant="ghost"
          :to="howToPlayBackDest"
        />
      </div>

      <div class="flex flex-col gap-6">
      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Objective</h2>
            <p class="section-copy">
              Score by sending the ball past your opponent. The first player to 11 points wins.
            </p>
          </div>
        </div>

        <div class="rules-grid">
          <article class="rule-card">
            <span class="rule-label">Win condition</span>
            <strong>First to 11 points</strong>
            <p>No 2-point lead is required. At 10-10, the next point wins 11-10.</p>
          </article>

          <article class="rule-card">
            <span class="rule-label">How points work</span>
            <strong>Ball exits the opponent side</strong>
            <p>If the ball passes the right edge, player 1 scores. If it passes the left edge, player 2 scores.</p>
          </article>

          <article class="rule-card">
            <span class="rule-label">After a point</span>
            <strong>1.5 second serve delay</strong>
            <p>The game pauses briefly after each point, then the ball is served again from the center.</p>
          </article>

          <article class="rule-card">
            <span class="rule-label">Next serve</span>
            <strong>The player who lost the point serves</strong>
            <p>Serve direction depends on who conceded the previous point.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Controls</h2>
            <p class="section-copy">
              Local and online matches use the same paddle directions. Online matches send those inputs to the server.
            </p>
          </div>
        </div>

        <div class="controls-grid">
          <article class="control-card">
            <span class="rule-label">Player 1</span>
            <strong>W / S</strong>
            <p><kbd>W</kbd> moves up. <kbd>S</kbd> moves down.</p>
          </article>

          <article class="control-card">
            <span class="rule-label">Player 2</span>
            <strong>↑ / ↓</strong>
            <p><kbd>↑</kbd> moves up. <kbd>↓</kbd> moves down.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Online match outcomes</h2>
            <p class="section-copy">
              Online Pong is authoritative on the backend. The server decides score, winner, disconnect outcomes, and final results.
            </p>
          </div>
        </div>

        <div class="rules-list">
          <div class="rules-list-row">
            <strong>Normal finish</strong>
            <span>The match ends immediately when one player reaches 11 points.</span>
          </div>
          <div class="rules-list-row">
            <strong>Leave match</strong>
            <span>If a player leaves explicitly, the opponent wins immediately by forfeit.</span>
          </div>
          <div class="rules-list-row">
            <strong>Unexpected disconnect</strong>
            <span>A disconnected player has 10 seconds to reconnect before losing the match.</span>
          </div>
          <div class="rules-list-row">
            <strong>Duplicate sessions</strong>
            <span>The same user cannot control two live sockets in the same room without a proper resume flow.</span>
          </div>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Tournaments</h2>
            <p class="section-copy">
              Tournament matches use the same core rules as normal online matches.
            </p>
          </div>
        </div>

        <div class="rules-list">
          <div class="rules-list-row">
            <strong>Advance by winning</strong>
            <span>Win your assigned tournament match to move to the next round.</span>
          </div>
          <div class="rules-list-row">
            <strong>Standard settings</strong>
            <span>Tournament match rooms use the default game settings for fairness.</span>
          </div>
          <div class="rules-list-row">
            <strong>Assigned room</strong>
            <span>Open your assigned match from the tournament page once the bracket is in progress.</span>
          </div>
        </div>
      </section>
      </div>
    </UContainer>
  </div>
</template>

<script setup lang="ts">
const route = useRoute()
const colorMode = useColorMode()

// ?back=/game?lobby=X  → return to exact lobby sub-view
// ?from=game           → return to /game (root, legacy)
// otherwise            → Home
const SAFE_BACK_RE = /^\/game(\?.*)?$/
const howToPlayBackDest = computed(() => {
  const back = route.query.back
  if (typeof back === 'string' && SAFE_BACK_RE.test(back)) return back
  if (route.query.from === 'game') return '/game'
  return '/'
})
const howToPlayBackLabel = computed(() =>
  howToPlayBackDest.value === '/' ? 'Home' : 'Back'
)
const isDark = computed(() => colorMode.value === 'dark')

useSeoMeta({
  title: 'How to Play',
  description: 'Read the implemented Pong rules, controls, scoring, and online win conditions.'
})
</script>

<style scoped>
.how-to-play-page {
  --surface-border: #d8deec;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --text-heading: #182130;
  --text-muted: #5e6b82;
  --text-subtle: #7f8aa3;
  --control-border: #ccd6e4;
  --control-bg: #eef2ff;
  --control-text: #243041;
  color: var(--text-heading);
}

.how-to-play-page-dark {
  --surface-border: #1a1a2e;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.78);
  --text-heading: #f4f4ff;
  --text-muted: #9b9bc7;
  --text-subtle: #6e6ea0;
  --control-border: #2e2e56;
  --control-bg: #1d1d38;
  --control-text: #f4f4ff;
}

.content-card {
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  background: var(--surface-bg);
  color: var(--text-heading);
  padding: 22px;
}

.rule-label {
  margin: 0;
  color: var(--text-subtle);
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
  display: inline-flex;
  margin-bottom: 0.45rem;
}

.section-header h2 {
  margin: 8px 0;
  color: var(--text-heading);
}

.section-copy,
.rule-card p,
.control-card p,
.rules-list-row span {
  margin: 0;
  color: var(--text-muted);
  line-height: 1.5;
}

.section-header {
  margin-bottom: 18px;
}

.rules-grid,
.controls-grid {
  display: grid;
  gap: 12px;
}

.rules-grid {
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
}

.controls-grid {
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
}

.rule-card,
.control-card,
.rules-list-row {
  border: 1px solid var(--surface-border);
  border-radius: 14px;
  background: var(--surface-bg-soft);
  padding: 18px;
}

.rule-card strong,
.control-card strong,
.rules-list-row strong {
  display: block;
  margin-bottom: 0.45rem;
  color: var(--text-heading);
}

.rules-list {
  display: grid;
  gap: 12px;
}

.rules-list-row {
  display: grid;
  gap: 0.25rem;
}

kbd {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 1.7rem;
  border-radius: 0.45rem;
  border: 1px solid var(--control-border);
  background: var(--control-bg);
  padding: 0.15rem 0.45rem;
  font-size: 0.82rem;
  color: var(--control-text);
}

@media (max-width: 860px) {
}
</style>
