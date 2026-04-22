<template>
  <div class="policy-page">
    <section class="policy-shell">
      <header class="page-header">
        <div>
          <p class="page-eyebrow">Legal</p>
          <h1>Terms of Service</h1>
          <p class="page-copy">
            These terms describe the basic rules for using PongHub, including account use, chat conduct, and fair play expectations.
          </p>
        </div>
        <NuxtLink to="/" class="page-link">Back to home</NuxtLink>
      </header>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Using PongHub</h2>
            <p class="section-copy">
              PongHub is a multiplayer Pong platform with chat, friends, tournaments, match history, and public profiles.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Account responsibility</strong>
            <p>You are responsible for the activity performed through your account and for keeping your login credentials private.</p>
          </article>
          <article class="policy-item">
            <strong>Accurate use</strong>
            <p>You should not impersonate other users or deliberately provide misleading profile information.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>User conduct</h2>
            <p class="section-copy">
              Social features are part of the project scope, so the rules for interacting with other users must be explicit.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Chat and interaction</strong>
            <p>Do not use chat, profile text, or friend interactions for harassment, abuse, spam, or intentionally disruptive behavior.</p>
          </article>
          <article class="policy-item">
            <strong>Respect other users</strong>
            <p>Do not misuse public profile pages, tournaments, or social tools to target or intimidate other players.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Game integrity</h2>
            <p class="section-copy">
              Multiplayer Pong and tournament progression only make sense if matches are played fairly.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Fair play</strong>
            <p>You must not attempt to bypass the server-authoritative match flow, manipulate match outcomes, or interfere with tournament brackets unfairly.</p>
          </article>
          <article class="policy-item">
            <strong>Tournament participation</strong>
            <p>If you register for a tournament, you are expected to play your assigned matches honestly and use only the assigned tournament match room.</p>
          </article>
          <article class="policy-item">
            <strong>Room usage</strong>
            <p>Online rooms and tournament match rooms must be used only by the players they are intended for. Unauthorized access attempts may be rejected by the backend.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Availability and project scope</h2>
            <p class="section-copy">
              PongHub is a course project. Features may evolve, and the service is provided without long-term availability guarantees.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Feature changes</strong>
            <p>Pages, APIs, tournament rules, matchmaking behavior, and UI flows may be changed during project development.</p>
          </article>
          <article class="policy-item">
            <strong>Work-in-progress features</strong>
            <p>Some features may appear in the product as they are being developed, including expanded authentication flows such as OAuth or two-factor authentication, and progression systems such as achievements. When those features are enabled, they are covered by these terms and must be used honestly and without abuse.</p>
          </article>
          <article class="policy-item">
            <strong>Service interruptions</strong>
            <p>During development or evaluation, the service may be restarted, reset, or rebuilt, which may affect temporary state or in-progress sessions.</p>
          </article>
        </div>
      </section>
    </section>
  </div>
</template>

<script setup lang="ts">
useSeoMeta({
  title: 'Terms of Service',
  description: 'Read the PongHub rules for account use, user conduct, and fair multiplayer gameplay.'
})
</script>

<style scoped>
.policy-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #06060b 0%, #0a0a12 100%);
  padding: 32px 16px 48px;
}

.policy-shell {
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

.page-eyebrow {
  margin: 0;
  color: #6e6ea0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
}

.page-header h1,
.section-header h2 {
  margin: 8px 0;
  color: #f4f4ff;
}

.page-copy,
.section-copy,
.policy-item p {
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

.policy-list {
  display: grid;
  gap: 12px;
}

.policy-item {
  border: 1px solid #1a1a2e;
  border-radius: 14px;
  background: rgba(8, 8, 14, 0.78);
  padding: 18px;
}

.policy-item strong {
  display: block;
  margin-bottom: 0.45rem;
  color: #f4f4ff;
}

@media (max-width: 860px) {
  .page-header {
    flex-direction: column;
  }
}
</style>
