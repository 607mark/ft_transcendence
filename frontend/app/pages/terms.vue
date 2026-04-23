<template>
  <div class="terms-page" :class="{ 'terms-page-dark': isDark }">
    <UPageHero
      :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
      title="Terms of Service"
      description="These terms describe the basic rules for using PongHub, including account use, chat conduct, and fair play expectations."
    >
      <template #top>
        <HeroBackground />
      </template>
    </UPageHero>

    <UContainer class="py-8 sm:py-10">
      <div class="mb-4">
        <UButton
          icon="i-lucide-arrow-left"
          label="Back"
          color="neutral"
          variant="ghost"
          @click="$router.back()"
        />
      </div>

      <div class="flex flex-col gap-6">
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
      </div>
    </UContainer>
  </div>
</template>

<script setup lang="ts">
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')

useSeoMeta({
  title: 'Terms of Service',
  description: 'Read the PongHub rules for account use, user conduct, and fair multiplayer gameplay.'
})
</script>

<style scoped>
.terms-page {
  --surface-border: #d8deec;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --text-heading: #182130;
  --text-muted: #5e6b82;
  color: var(--text-heading);
}

.terms-page-dark {
  --surface-border: #1a1a2e;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.78);
  --text-heading: #f4f4ff;
  --text-muted: #9b9bc7;
}

.content-card {
  border: 1px solid var(--surface-border);
  border-radius: 16px;
  background: var(--surface-bg);
  color: var(--text-heading);
  padding: 22px;
}

.section-header {
  margin-bottom: 18px;
}

.section-header h2 {
  margin: 8px 0;
  color: var(--text-heading);
}

.section-copy,
.policy-item p {
  margin: 0;
  color: var(--text-muted);
  line-height: 1.5;
}

.policy-list {
  display: grid;
  gap: 12px;
}

.policy-item {
  border: 1px solid var(--surface-border);
  border-radius: 14px;
  background: var(--surface-bg-soft);
  padding: 18px;
}

.policy-item strong {
  display: block;
  margin-bottom: 0.45rem;
  color: var(--text-heading);
}
</style>
