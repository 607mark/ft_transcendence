<template>
  <div class="policy-page">
    <section class="policy-shell">
      <header class="page-header">
        <div>
          <p class="page-eyebrow">Legal</p>
          <h1>Privacy Policy</h1>
          <p class="page-copy">
            This policy describes what PongHub stores, why it is stored, and how that data is used inside the application.
          </p>
        </div>
        <NuxtLink to="/" class="page-link">Back to home</NuxtLink>
      </header>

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
    </section>
  </div>
</template>

<script setup lang="ts">
useSeoMeta({
  title: 'Privacy Policy',
  description: 'Read how PongHub stores and uses account, profile, social, and game data.'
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
