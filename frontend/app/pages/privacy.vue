<template>
  <div class="privacy-page" :class="{ 'privacy-page-dark': isDark }">
    <UPageHero
      :ui="{ container: 'flex flex-col lg:grid py-8 sm:py-10 lg:py-12 gap-6 sm:gap-y-8' }"
      title="Privacy Policy"
      description="This policy describes what PongHub stores, why it is stored, and how that data is used inside the application."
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
            <h2>What we collect</h2>
            <p class="section-copy">
              PongHub stores only the data needed to authenticate users, run matches, and provide social features.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Account data</strong>
            <p>We store your username, email address, and a hashed password. Passwords are not stored in plain text.</p>
          </article>
          <article class="policy-item">
            <strong>Profile data</strong>
            <p>We store your display name, bio, avatar image, and last-seen timestamp for your public profile and presence features.</p>
          </article>
          <article class="policy-item">
            <strong>Social data</strong>
            <p>We store friendship requests, accepted friendships, chat threads, and direct chat messages between users.</p>
          </article>
          <article class="policy-item">
            <strong>Game data</strong>
            <p>We store persisted match records, match participants, winners, losses, leaderboard aggregates, tournament entries, tournament brackets, and game customization settings.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Why we store it</h2>
            <p class="section-copy">
              Data is stored only to make the core product work and to show users the results of their activity.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Authentication</strong>
            <p>Your credentials are used to sign you in securely and protect your account.</p>
          </article>
          <article class="policy-item">
            <strong>Gameplay and rankings</strong>
            <p>Match results and tournament data are used to determine winners, progress tournament brackets, and populate leaderboard and history pages.</p>
          </article>
          <article class="policy-item">
            <strong>User interaction</strong>
            <p>Profile, friendship, chat, and presence data are used so users can find each other, communicate, and see who is currently online.</p>
          </article>
          <article class="policy-item">
            <strong>Customization</strong>
            <p>Saved game settings are stored so local matches and room creation can use your chosen speeds and colors.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Current and planned data scope</h2>
            <p class="section-copy">
              This section distinguishes current production data from features that are still being developed.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>OAuth and 2FA (work in progress)</strong>
            <p>OAuth provider login and two-factor authentication are planned features. They are not part of the standard user flow today, but future builds may store provider account identifiers, authentication provider metadata, or second-factor verification secrets when those features are enabled.</p>
          </article>
          <article class="policy-item">
            <strong>Achievements and progression (work in progress)</strong>
            <p>PongHub already stores match results, rankings, and leaderboard data. Achievement and progression features are still under development and may add stored achievement records or progression milestones linked to user match history in future builds.</p>
          </article>
        </div>
      </section>

      <section class="content-card">
        <div class="section-header">
          <div>
            <h2>Public visibility</h2>
            <p class="section-copy">
              Some information is visible to other users as part of the social features of the platform.
            </p>
          </div>
        </div>

        <div class="policy-list">
          <article class="policy-item">
            <strong>Visible to other users</strong>
            <p>Your public profile may show your username, display name, bio, avatar, and presence status. Match results may also appear in leaderboards, tournament brackets, and match history views.</p>
          </article>
          <article class="policy-item">
            <strong>Not exposed publicly</strong>
            <p>Your email address and password are not shown on public profile pages.</p>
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
  title: 'Privacy Policy',
  description: 'Read how PongHub stores and uses account, profile, social, and game data.'
})
</script>

<style scoped>
.privacy-page {
  --surface-border: #d8deec;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --text-heading: #182130;
  --text-muted: #5e6b82;
  color: var(--text-heading);
}

.privacy-page-dark {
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
