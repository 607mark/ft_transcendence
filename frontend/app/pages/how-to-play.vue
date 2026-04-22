<template>
  <div class="stats-page">
    <section class="stats-shell">
      <header class="page-header">
        <div>
          <p class="page-eyebrow">Rules</p>
          <h1>How to play</h1>
          <p class="page-copy">
            These are the implemented Pong rules used by local play, online rooms, and tournament matches.
          </p>
        </div>
        <NuxtLink to="/game" class="page-link">Back to game lobby</NuxtLink>
      </header>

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
    </section>
  </div>
</template>

<script setup lang="ts">
useSeoMeta({
  title: 'How to Play',
  description: 'Read the implemented Pong rules, controls, scoring, and online win conditions.'
})
</script>

<style scoped>
.stats-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #06060b 0%, #0a0a12 100%);
  padding: 32px 16px 48px;
}

.stats-shell {
  width: min(1120px, 100%);
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 24px;
}

.page-header,
.content-card {
  border: 1px solid #1a1a2e;
  border-radius: 16px;
  background: rgba(12, 12, 20, 0.92);
  color: #f4f4ff;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  padding: 24px;
}

.page-eyebrow,
.rule-label {
  margin: 0;
  color: #6e6ea0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
}

.rule-label {
  display: inline-flex;
  margin-bottom: 0.45rem;
}

.page-header h1,
.section-header h2 {
  margin: 8px 0;
  color: #f4f4ff;
}

.page-copy,
.section-copy,
.rule-card p,
.control-card p,
.rules-list-row span {
  margin: 0;
  color: #9b9bc7;
  line-height: 1.5;
}

.page-link {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 10px 14px;
  border: 1px solid #2e2e56;
  border-radius: 10px;
  background: #1d1d38;
  color: #f0f0ff;
  font-family: monospace;
  font-size: 13px;
  text-decoration: none;
  transition: background 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
}

.page-link:hover {
  background: #26264a;
}

.content-card {
  padding: 22px;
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
  border: 1px solid #1a1a2e;
  border-radius: 14px;
  background: rgba(8, 8, 14, 0.78);
  padding: 18px;
}

.rule-card strong,
.control-card strong,
.rules-list-row strong {
  display: block;
  margin-bottom: 0.45rem;
  color: #f4f4ff;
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
  border: 1px solid #2e2e56;
  background: #1d1d38;
  padding: 0.15rem 0.45rem;
  font-size: 0.82rem;
  color: #f4f4ff;
}

@media (max-width: 860px) {
  .page-header {
    flex-direction: column;
  }
}
</style>
