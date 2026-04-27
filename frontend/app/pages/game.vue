<template>
  <div class="game-page" :class="{ 'game-page-dark': isDark }">

    <!-- ── LOBBY ──────────────────────────────────────────────────── -->
    <div v-if="showLobby" class="lobby-card">

      <!-- top bar: single contextual back button -->
      <div class="lobby-topbar">
        <UButton
          icon="i-lucide-arrow-left"
          :label="lobbyBackLabel"
          color="neutral"
          variant="ghost"
          :to="selectedMode === null ? '/' : undefined"
          @click="selectedMode !== null && handleLobbyBack()"
        />
        <p class="lobby-eyebrow">Game Lobby</p>
        <div class="lobby-topbar-spacer" />
      </div>

      <!-- ── mode tiles ───────────────────────────────────────────── -->
      <template v-if="selectedMode === null">
        <h1 class="lobby-title">Choose game mode</h1>
        <div class="mode-tiles">
          <button class="mode-tile" type="button" @click="selectMode('local')">
            <span class="mode-tile-label">Local</span>
            <span class="mode-tile-hint">Same keyboard</span>
          </button>
          <button class="mode-tile" type="button" @click="selectMode('online')">
            <span class="mode-tile-label">Online</span>
            <span class="mode-tile-hint">Room code</span>
          </button>
          <button class="mode-tile" type="button" @click="selectMode('tournament')">
            <span class="mode-tile-label">Tournament</span>
            <span class="mode-tile-hint">Brackets</span>
          </button>
        </div>
      </template>

      <!-- ── local sub-view ──────────────────────────────────────── -->
      <template v-else-if="selectedMode === 'local'">
        <div class="subview-body">
          <p class="subview-title">Local</p>
          <p class="subview-tldr">
            Player 1 (left) &nbsp;·&nbsp; <kbd>W</kbd> up &nbsp; <kbd>S</kbd> down<br>
            Player 2 (right) &nbsp;·&nbsp; <kbd>↑</kbd> up &nbsp; <kbd>↓</kbd> down<br>
            First to 11 wins
          </p>
          <NuxtLink class="subview-readmore" to="/how-to-play?back=/game?lobby=local">Read more ↗</NuxtLink>

          <div class="custom-section">
            <button class="custom-toggle" type="button" @click="showCustomizationPanel = !showCustomizationPanel">
              <UIcon name="i-lucide-settings" style="width:14px;height:14px" />
              Customization
              <UIcon
                :name="showCustomizationPanel ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                style="width:12px;height:12px;margin-left:auto"
              />
            </button>
            <Transition :css="false" @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter" @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave">
            <div v-if="showCustomizationPanel" class="custom-panel">
              <p v-if="!isLoggedIn" class="custom-guest-note">
                Log in to save settings permanently. Changes apply to this session only.
              </p>
              <div class="settings-grid">
                <label class="settings-field">
                  <span class="settings-label">Ball speed</span>
                  <input v-model.number="gameSettings.ballSpeed" class="settings-range" type="range" min="150" max="600" step="10">
                  <span class="settings-value">{{ gameSettings.ballSpeed }}</span>
                </label>
                <label class="settings-field">
                  <span class="settings-label">Paddle speed</span>
                  <input v-model.number="gameSettings.paddleSpeed" class="settings-range" type="range" min="200" max="800" step="10">
                  <span class="settings-value">{{ gameSettings.paddleSpeed }}</span>
                </label>
                <label class="settings-field settings-field-color">
                  <span class="settings-label">Background</span>
                  <div class="settings-color-row">
                    <input v-model="gameSettings.backgroundColor" class="settings-color-input" type="color">
                    <code class="settings-color-code">{{ gameSettings.backgroundColor }}</code>
                  </div>
                </label>
                <label class="settings-field settings-field-color">
                  <span class="settings-label">Center line</span>
                  <div class="settings-color-row">
                    <input v-model="gameSettings.centerLineColor" class="settings-color-input" type="color">
                    <code class="settings-color-code">{{ gameSettings.centerLineColor }}</code>
                  </div>
                </label>
                <label class="settings-field settings-field-color">
                  <span class="settings-label">Paddle</span>
                  <div class="settings-color-row">
                    <input v-model="gameSettings.paddleColor" class="settings-color-input" type="color">
                    <code class="settings-color-code">{{ gameSettings.paddleColor }}</code>
                  </div>
                </label>
                <label class="settings-field settings-field-color">
                  <span class="settings-label">Ball</span>
                  <div class="settings-color-row">
                    <input v-model="gameSettings.ballColor" class="settings-color-input" type="color">
                    <code class="settings-color-code">{{ gameSettings.ballColor }}</code>
                  </div>
                </label>
              </div>
              <div class="settings-preview">
                <span class="status-label">Preview</span>
                <div
                  class="settings-preview-canvas"
                  :style="{ background: gameSettings.backgroundColor, borderColor: gameSettings.centerLineColor }"
                >
                  <span class="settings-preview-line" :style="{ background: gameSettings.centerLineColor }" />
                  <span class="settings-preview-paddle settings-preview-paddle-left" :style="{ background: gameSettings.paddleColor }" />
                  <span class="settings-preview-paddle settings-preview-paddle-right" :style="{ background: gameSettings.paddleColor }" />
                  <span class="settings-preview-ball" :style="{ background: gameSettings.ballColor, boxShadow: `0 0 14px ${gameSettings.ballColor}` }" />
                </div>
              </div>
              <div class="custom-actions">
                <button
                  class="lobby-button lobby-button-secondary"
                  type="button"
                  :disabled="isLoadingGameSettings || isSavingGameSettings"
                  @click="resetGameSettingsForm"
                >
                  Restore defaults
                </button>
                <button
                  v-if="isLoggedIn"
                  class="lobby-button"
                  type="button"
                  :disabled="isLoadingGameSettings || isSavingGameSettings || !hasUnsavedGameSettings"
                  @click="saveGameSettings"
                >
                  {{ isSavingGameSettings ? 'Saving…' : 'Save settings' }}
                </button>
              </div>
            </div>
            </Transition>
          </div>

          <button class="lobby-button lobby-cta" type="button" @click="startLocalGame">
            Start
          </button>
        </div>
      </template>

      <!-- ── online sub-view ─────────────────────────────────────── -->
      <template v-else-if="selectedMode === 'online'">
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
        <template v-else-if="onlineStep === 'choose'">
          <div class="subview-body">
            <p class="subview-title">Online</p>
            <div class="mode-tiles mode-tiles-sm">
              <button class="mode-tile" type="button" @click="onlineStep = 'host'">
                <span class="mode-tile-label">Host</span>
                <span class="mode-tile-hint">Create a room</span>
              </button>
              <button class="mode-tile" type="button" @click="onlineStep = 'join'">
                <span class="mode-tile-label">Join</span>
                <span class="mode-tile-hint">Enter room code</span>
              </button>
            </div>
          </div>
        </template>

        <!-- host sub-view -->
        <template v-else-if="onlineStep === 'host'">
          <div class="subview-body">
            <p class="subview-title">Host</p>
            <p class="subview-tldr">
              <kbd>W</kbd> / <kbd>S</kbd> or <kbd>↑</kbd> / <kbd>↓</kbd> to move &nbsp;·&nbsp; First to 11 wins
            </p>
            <NuxtLink class="subview-readmore" to="/how-to-play?back=/game?lobby=online-host">Read more ↗</NuxtLink>

            <div class="custom-section">
              <button class="custom-toggle" type="button" @click="showCustomizationPanel = !showCustomizationPanel">
                <UIcon name="i-lucide-settings" style="width:14px;height:14px" />
                Customization
                <UIcon
                  :name="showCustomizationPanel ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                  style="width:12px;height:12px;margin-left:auto"
                />
              </button>
              <Transition :css="false" @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter" @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave">
              <div v-if="showCustomizationPanel" class="custom-panel">
                <p v-if="!isLoggedIn" class="custom-guest-note">
                  Log in to save settings permanently. Changes apply to this session only.
                </p>
                <div class="settings-grid">
                  <label class="settings-field">
                    <span class="settings-label">Ball speed</span>
                    <input v-model.number="gameSettings.ballSpeed" class="settings-range" type="range" min="150" max="600" step="10">
                    <span class="settings-value">{{ gameSettings.ballSpeed }}</span>
                  </label>
                  <label class="settings-field">
                    <span class="settings-label">Paddle speed</span>
                    <input v-model.number="gameSettings.paddleSpeed" class="settings-range" type="range" min="200" max="800" step="10">
                    <span class="settings-value">{{ gameSettings.paddleSpeed }}</span>
                  </label>
                  <label class="settings-field settings-field-color">
                    <span class="settings-label">Background</span>
                    <div class="settings-color-row">
                      <input v-model="gameSettings.backgroundColor" class="settings-color-input" type="color">
                      <code class="settings-color-code">{{ gameSettings.backgroundColor }}</code>
                    </div>
                  </label>
                  <label class="settings-field settings-field-color">
                    <span class="settings-label">Center line</span>
                    <div class="settings-color-row">
                      <input v-model="gameSettings.centerLineColor" class="settings-color-input" type="color">
                      <code class="settings-color-code">{{ gameSettings.centerLineColor }}</code>
                    </div>
                  </label>
                  <label class="settings-field settings-field-color">
                    <span class="settings-label">Paddle</span>
                    <div class="settings-color-row">
                      <input v-model="gameSettings.paddleColor" class="settings-color-input" type="color">
                      <code class="settings-color-code">{{ gameSettings.paddleColor }}</code>
                    </div>
                  </label>
                  <label class="settings-field settings-field-color">
                    <span class="settings-label">Ball</span>
                    <div class="settings-color-row">
                      <input v-model="gameSettings.ballColor" class="settings-color-input" type="color">
                      <code class="settings-color-code">{{ gameSettings.ballColor }}</code>
                    </div>
                  </label>
                </div>
                <div class="settings-preview">
                  <span class="status-label">Preview</span>
                  <div
                    class="settings-preview-canvas"
                    :style="{ background: gameSettings.backgroundColor, borderColor: gameSettings.centerLineColor }"
                  >
                    <span class="settings-preview-line" :style="{ background: gameSettings.centerLineColor }" />
                    <span class="settings-preview-paddle settings-preview-paddle-left" :style="{ background: gameSettings.paddleColor }" />
                    <span class="settings-preview-paddle settings-preview-paddle-right" :style="{ background: gameSettings.paddleColor }" />
                    <span class="settings-preview-ball" :style="{ background: gameSettings.ballColor, boxShadow: `0 0 14px ${gameSettings.ballColor}` }" />
                  </div>
                </div>
                <div class="custom-actions">
                  <button
                    class="lobby-button lobby-button-secondary"
                    type="button"
                    :disabled="isLoadingGameSettings || isSavingGameSettings"
                    @click="resetGameSettingsForm"
                  >
                    Restore defaults
                  </button>
                  <button
                    v-if="isLoggedIn"
                    class="lobby-button"
                    type="button"
                    :disabled="isLoadingGameSettings || isSavingGameSettings || !hasUnsavedGameSettings"
                    @click="saveGameSettings"
                  >
                    {{ isSavingGameSettings ? 'Saving…' : 'Save settings' }}
                  </button>
                </div>
              </div>
              </Transition>
            </div>

            <button class="lobby-button lobby-cta" type="button" @click="createRoom">
              Host room
            </button>
          </div>
        </template>

        <!-- join sub-view -->
        <template v-else-if="onlineStep === 'join'">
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
                @keyup.enter="joinOnlineRoom"
              >
              <button class="lobby-button lobby-cta" type="button" :disabled="!canJoinRoom" @click="joinOnlineRoom">
                Join room
              </button>
            </div>
          </div>
        </template>
      </template>

      <!-- ── tournament sub-view ────────────────────────────────── -->
      <template v-else-if="selectedMode === 'tournament'">
        <div class="subview-body">
          <div class="tournament-header">
            <p class="subview-title">Tournaments</p>
            <button
              class="refresh-btn"
              type="button"
              :disabled="isLoadingTournaments || isTournamentRefreshing"
              :title="isTournamentRefreshing ? 'Refreshing…' : 'Refresh'"
              @click="loadTournamentPanel(true)"
            >
              <UIcon
                name="i-lucide-refresh-cw"
                :class="{ 'spin': isTournamentRefreshing }"
                style="width:14px;height:14px"
              />
            </button>
          </div>

          <!-- not logged in -->
          <template v-if="!isLoggedIn">
            <p class="subview-tldr">Log in to view your registered and urgent tournament matches.</p>
            <div class="lobby-actions">
              <button class="lobby-button" type="button" @click="goToLogin">Log in</button>
              <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">Sign up</button>
            </div>
          </template>

          <!-- loading -->
          <template v-else-if="isLoadingTournaments">
            <p class="subview-tldr">Loading tournaments…</p>
          </template>

          <!-- error -->
          <template v-else-if="tournamentLoadError">
            <p class="tournament-error">{{ tournamentLoadError }}</p>
            <button class="lobby-button" type="button" @click="loadTournamentPanel(false)">Try again</button>
          </template>

          <!-- sections -->
          <template v-else>
            <!-- Urgent -->
            <div class="tourney-section">
              <button class="tourney-section-toggle" type="button" @click="tournamentSectionOpen.urgent = !tournamentSectionOpen.urgent">
                <span class="tourney-section-label">
                  Urgent — match ready
                  <span v-if="urgentMatches.length" class="tourney-count tourney-count-urgent">{{ urgentMatches.length }}</span>
                </span>
                <UIcon
                  :name="tournamentSectionOpen.urgent ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                  style="width:12px;height:12px;flex-shrink:0"
                />
              </button>
              <Transition :css="false" @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter" @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave">
              <div v-if="tournamentSectionOpen.urgent" class="tourney-section-body">
                <p v-if="urgentMatches.length === 0" class="tourney-empty">No matches waiting for you.</p>
                <template v-else>
                  <div v-for="item in urgentMatches" :key="item.matchId" class="tourney-row tourney-row-urgent">
                    <div class="tourney-row-info">
                      <NuxtLink class="tourney-row-name tourney-name-link" :to="`/tournaments/${item.tournamentId}?back=/game?lobby=tournament`">{{ item.tournamentName }}</NuxtLink>
                      <span class="tourney-row-meta">Match #{{ item.matchId }}</span>
                    </div>
                    <div class="tourney-row-actions">
                      <button
                        class="lobby-button tourney-play-btn"
                        type="button"
                        :disabled="isLaunchingTournamentMatch !== null"
                        @click="playTournamentMatch(item.matchId)"
                      >
                        {{ isLaunchingTournamentMatch === item.matchId ? 'Opening…' : 'Play →' }}
                      </button>
                    </div>
                  </div>
                </template>
              </div>
              </Transition>
            </div>

            <!-- Registered -->
            <div class="tourney-section">
              <button class="tourney-section-toggle" type="button" @click="tournamentSectionOpen.registered = !tournamentSectionOpen.registered">
                <span class="tourney-section-label">
                  Registered
                  <span v-if="registeredTournaments.length" class="tourney-count">{{ registeredTournaments.length }}</span>
                </span>
                <UIcon
                  :name="tournamentSectionOpen.registered ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                  style="width:12px;height:12px;flex-shrink:0"
                />
              </button>
              <Transition :css="false" @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter" @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave">
              <div v-if="tournamentSectionOpen.registered" class="tourney-section-body">
                <p v-if="registeredTournaments.length === 0" class="tourney-empty">You're not registered in any tournament.</p>
                <template v-else>
                  <div v-for="t in registeredTournaments" :key="t.id" class="tourney-row">
                    <div class="tourney-row-info">
                      <NuxtLink class="tourney-row-name tourney-name-link" :to="`/tournaments/${t.id}?back=/game?lobby=tournament`">{{ t.name }}</NuxtLink>
                      <span class="tourney-row-meta">{{ t.status === 'open' ? 'Waiting to start' : 'In progress' }}</span>
                    </div>
                    <button
                      v-if="t.status === 'open'"
                      class="lobby-button tourney-play-btn tourney-btn-danger"
                      type="button"
                      :disabled="isUnregisteringTournamentId !== null"
                      @click="unregisterTournament(t.id)"
                    >
                      {{ isUnregisteringTournamentId === t.id ? 'Leaving…' : 'Leave' }}
                    </button>
                  </div>
                </template>
              </div>
              </Transition>
            </div>

            <!-- Available to join -->
            <div class="tourney-section">
              <button class="tourney-section-toggle" type="button" @click="tournamentSectionOpen.available = !tournamentSectionOpen.available">
                <span class="tourney-section-label">
                  Available to join
                  <span v-if="availableTournaments.length" class="tourney-count">{{ availableTournaments.length }}</span>
                </span>
                <UIcon
                  :name="tournamentSectionOpen.available ? 'i-lucide-chevron-up' : 'i-lucide-chevron-down'"
                  style="width:12px;height:12px;flex-shrink:0"
                />
              </button>
              <Transition :css="false" @before-enter="beforeExpandEnter" @enter="onExpandEnter" @after-enter="afterExpandEnter" @before-leave="beforeExpandLeave" @leave="onExpandLeave" @after-leave="afterExpandLeave">
              <div v-if="tournamentSectionOpen.available" class="tourney-section-body">
                <p v-if="availableTournaments.length === 0" class="tourney-empty">No open tournaments to join right now.</p>
                <template v-else>
                  <div v-for="t in availableTournaments" :key="t.id" class="tourney-row">
                    <div class="tourney-row-info">
                      <NuxtLink class="tourney-row-name tourney-name-link" :to="`/tournaments/${t.id}?back=/game?lobby=tournament`">{{ t.name }}</NuxtLink>
                      <span class="tourney-row-meta">{{ t.registered_count }} / {{ t.max_players }} players</span>
                    </div>
                    <button
                      class="lobby-button tourney-play-btn"
                      type="button"
                      :disabled="isJoiningTournamentId !== null"
                      @click="joinTournament(t.id)"
                    >
                      {{ isJoiningTournamentId === t.id ? 'Joining…' : 'Join' }}
                    </button>
                  </div>
                </template>
              </div>
              </Transition>
            </div>
          </template>
        </div>
      </template>
    </div>

    <!-- ── IN-GAME ─────────────────────────────────────────────────── -->
    <template v-else>
      <div v-if="showOnlineAuthPrompt" class="auth-room-card">
        <p class="auth-room-title">Online match locked</p>
        <p class="auth-room-description">
          Log in or create an account to join room <strong>{{ roomId }}</strong>.
        </p>
        <div class="auth-room-actions">
          <button class="lobby-button" type="button" @click="goToLogin">Log in</button>
          <button class="lobby-button lobby-button-secondary" type="button" @click="goToSignup">Sign up</button>
        </div>
      </div>

      <template v-else>
        <!-- top bar: back + compact room pill -->
        <div class="game-topbar">
          <UButton
            icon="i-lucide-arrow-left"
            label="Back"
            color="neutral"
            variant="ghost"
            @click="isOnlineMode ? leaveRoom() : router.push('/game')"
          />
          <div v-if="isOnlineMode && roomId && onlineSnapshot.connectionState !== 'error'" class="room-pill">
            <span class="room-pill-code">{{ roomId }}</span>
            <span class="room-pill-sep">·</span>
            <span class="room-pill-status">{{ statusLabel }}</span>
            <button class="room-pill-btn" type="button" @click="copyRoomCode">
              <UIcon name="i-lucide-copy" style="width:11px;height:11px" />Code
            </button>
            <button class="room-pill-btn" type="button" @click="copyRoomLink">
              <UIcon name="i-lucide-copy" style="width:11px;height:11px" />Link
            </button>
            <button class="room-pill-btn room-pill-btn-danger" type="button" @click="leaveRoom">Leave</button>
          </div>
        </div>

        <!-- fatal connection error: no canvas, no controls -->
        <div v-if="isOnlineMode && onlineSnapshot.connectionState === 'error'" class="auth-room-card">
          <p class="auth-room-title">Connection failed</p>
          <p class="auth-room-description">{{ onlineSnapshot.errorMessage || 'Could not connect to this room.' }}</p>
        </div>

        <template v-else>
          <div
            v-if="isOnlineMode && onlineSnapshot.connectionState !== 'playing'"
            class="room-panel"
          >
            <p class="room-panel-title">{{ onlinePanelTitle }}</p>
            <p class="room-panel-description">{{ onlinePanelDescription }}</p>
          </div>

          <canvas ref="canvasRef" class="game-canvas" />

          <div v-if="isOnlineMode && matchEndMessage" class="notice">
            {{ matchEndMessage }}
          </div>
          <div v-if="isOnlineMode && onlineSnapshot.infoMessage" class="notice">
            {{ onlineSnapshot.infoMessage }}
          </div>

          <div v-if="isTouchDevice && onlineSnapshot.connectionState !== 'error'" class="mobile-controls-wrapper">
            <div v-if="!isOnlineMode" class="mobile-controls-row">
              <div class="mobile-controls-col">
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('w', true)" @pointerup.prevent="handleVirtualKey('w', false)" @pointercancel.prevent="handleVirtualKey('w', false)" @contextmenu.prevent>P1 UP</button>
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('s', true)" @pointerup.prevent="handleVirtualKey('s', false)" @pointercancel.prevent="handleVirtualKey('s', false)" @contextmenu.prevent>P1 DOWN</button>
              </div>
              <div class="mobile-controls-col">
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowUp', true)" @pointerup.prevent="handleVirtualKey('ArrowUp', false)" @pointercancel.prevent="handleVirtualKey('ArrowUp', false)" @contextmenu.prevent>P2 UP</button>
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowDown', true)" @pointerup.prevent="handleVirtualKey('ArrowDown', false)" @pointercancel.prevent="handleVirtualKey('ArrowDown', false)" @contextmenu.prevent>P2 DOWN</button>
              </div>
            </div>
            <div v-else class="mobile-controls-row">
              <div class="mobile-controls-col">
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowUp', true)" @pointerup.prevent="handleVirtualKey('ArrowUp', false)" @pointercancel.prevent="handleVirtualKey('ArrowUp', false)" @contextmenu.prevent>UP</button>
                <button class="mobile-btn" @pointerdown.prevent="handleVirtualKey('ArrowDown', true)" @pointerup.prevent="handleVirtualKey('ArrowDown', false)" @pointercancel.prevent="handleVirtualKey('ArrowDown', false)" @contextmenu.prevent>DOWN</button>
              </div>
            </div>
          </div>

          <div class="controls">
            <div v-if="!isOnlineMode" class="controls-group">
              <span class="controls-label">Player 1</span>
              <span><kbd>W</kbd> up &nbsp; <kbd>S</kbd> down</span>
            </div>
            <div v-if="!isOnlineMode" class="controls-separator" />
            <div v-if="!isOnlineMode" class="controls-group">
              <span class="controls-label">Player 2</span>
              <span><kbd>↑</kbd> up &nbsp; <kbd>↓</kbd> down</span>
            </div>
            <div class="controls-separator" />
            <div class="controls-group">
              <span class="controls-label">{{ isOnlineMode ? 'Online controls' : 'Game' }}</span>
              <span v-if="isOnlineMode"><kbd>W</kbd>/<kbd>↑</kbd> up &nbsp; <kbd>S</kbd>/<kbd>↓</kbd> down</span>
              <span v-else>First to 11 points wins</span>
            </div>
          </div>
        </template>
      </template>
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { LocalGame } from '../../game/LocalGame'
import { OnlineGame, type OnlineGameSnapshot } from '../../game/OnlineGame'
import { DEFAULT_GAME_SETTINGS, type GameCustomizationSettings } from '../../game/settings'
import { apiCreateGameRoom, apiGetGameSettings, apiSaveGameSettings } from '@/services/game'
import {
  apiListTournaments,
  apiGetTournament,
  apiCreateTournamentMatchRoom,
  apiRegisterTournament,
  apiUnregisterTournament,
  type TournamentSummary
} from '@/services/tournaments'
import { useUserStore } from '@/stores/user'

definePageMeta({ layout: false })

type RunningGame = {
  stop: () => void
  setVirtualKey?: (key: string, isDown: boolean) => void
}

const canvasRef = ref<HTMLCanvasElement | null>(null)
const route = useRoute()
const router = useRouter()
const toast = useAppToast()
const userStore = useUserStore()
const colorMode = useColorMode()
const isDark = computed(() => colorMode.value === 'dark')

const isTouchDevice = ref(false)

// lobby state
const selectedMode = ref<null | 'local' | 'online' | 'tournament'>(null)
const onlineStep = ref<'choose' | 'host' | 'join'>('choose')
const roomDraft = ref('')
// tournament panel state
type UrgentMatch = { tournamentId: number; tournamentName: string; matchId: number }
const isLoadingTournaments = ref(false)
const isTournamentRefreshing = ref(false)
const tournamentLoadError = ref<string | null>(null)
const urgentMatches = ref<UrgentMatch[]>([])
const registeredTournaments = ref<TournamentSummary[]>([])
const availableTournaments = ref<TournamentSummary[]>([])
const tournamentSectionOpen = ref({ urgent: true, registered: true, available: true })
const isLaunchingTournamentMatch = ref<number | null>(null)
const isJoiningTournamentId = ref<number | null>(null)
const isUnregisteringTournamentId = ref<number | null>(null)

// settings state
const showCustomizationPanel = ref(false)
const isLoadingGameSettings = ref(false)
const isSavingGameSettings = ref(false)
const gameSettings = ref<GameCustomizationSettings>({ ...DEFAULT_GAME_SETTINGS })
const savedGameSettings = ref<GameCustomizationSettings>({ ...DEFAULT_GAME_SETTINGS })

const roomId = computed(() => {
  const value = route.query.room
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : null
})

const isLocalMode = computed(() => route.query.mode === 'local')
const isOnlineMode = computed(() => roomId.value !== null)
const showLobby = computed(() => !isLocalMode.value && !isOnlineMode.value)
const isLoggedIn = computed(() => userStore.isLoggedIn)
const authToken = computed(() => (isLoggedIn.value ? userStore.getToken : ''))
const ROOM_CODE_PATTERN = /^[A-Z0-9]{4}$/
const canJoinRoom = computed(() => ROOM_CODE_PATTERN.test(roomDraft.value) && isLoggedIn.value)
const authRedirectPath = computed(() => {
  if (isOnlineMode.value || isLocalMode.value) {
    return route.fullPath || '/game'
  }

  if (selectedMode.value === 'local') {
    return '/game?lobby=local'
  }

  if (selectedMode.value === 'tournament') {
    return '/game?lobby=tournament'
  }

  if (selectedMode.value === 'online') {
    if (onlineStep.value === 'host') {
      return '/game?lobby=online-host'
    }
    if (onlineStep.value === 'join') {
      return '/game?lobby=online-join'
    }
    return '/game?lobby=online'
  }

  return route.fullPath || '/game'
})
const showOnlineAuthPrompt = computed(() => isOnlineMode.value && onlineSnapshot.value.errorCode === 'AUTH_REQUIRED')
const hasUnsavedGameSettings = computed(() =>
  JSON.stringify(gameSettings.value) !== JSON.stringify(savedGameSettings.value)
)

const onlineSnapshot = ref<OnlineGameSnapshot>({
  connectionState: 'connecting',
  roomId: '',
  playerNumber: null,
  connectedPlayers: 0,
  resumed: false,
  gameState: null,
  score: [0, 0],
  errorCode: null,
  errorMessage: null,
  infoMessage: null,
  matchEndReason: null
})

const statusLabel = computed(() => {
  switch (onlineSnapshot.value.connectionState) {
    case 'connecting':   return 'Connecting'
    case 'waiting':      return 'Waiting'
    case 'ready':        return 'Ready'
    case 'playing':      return 'Playing'
    case 'disconnected': return 'Disconnected'
    case 'finished':     return 'Finished'
    case 'error':        return 'Error'
  }
})

const onlinePanelTitle = computed(() => {
  switch (onlineSnapshot.value.connectionState) {
    case 'connecting':   return 'Connecting'
    case 'waiting':      return 'Waiting room'
    case 'ready':        return 'Room ready'
    case 'playing':      return 'Match in progress'
    case 'disconnected': return 'Waiting for reconnect'
    case 'finished':     return 'Match finished'
    case 'error':        return 'Connection error'
  }
})

const onlinePanelDescription = computed(() => {
  switch (onlineSnapshot.value.connectionState) {
    case 'connecting':   return 'Connecting to the match.'
    case 'waiting':      return 'Waiting for a second player to join this room.'
    case 'ready':        return 'Both players are here. Starting now.'
    case 'playing':      return 'Live match.'
    case 'disconnected': return 'Waiting for the disconnected player to come back.'
    case 'finished':     return 'The room stays open until you leave it.'
    case 'error':        return onlineSnapshot.value.errorMessage || 'Could not connect to the match.'
  }
})

const matchEndMessage = computed(() => {
  switch (onlineSnapshot.value.matchEndReason) {
    case 'score':              return 'Match finished.'
    case 'left_match':         return 'Match finished: opponent left the match.'
    case 'disconnect_timeout': return 'Match finished: opponent did not reconnect in time.'
    default:                   return null
  }
})

let game: RunningGame | null = null

function cloneGameSettings(settings: GameCustomizationSettings): GameCustomizationSettings {
  return { ...settings }
}

function applyGameSettings(settings: GameCustomizationSettings) {
  gameSettings.value = cloneGameSettings(settings)
}

async function loadGameSettings() {
  if (!authToken.value) {
    savedGameSettings.value = cloneGameSettings(DEFAULT_GAME_SETTINGS)
    applyGameSettings(DEFAULT_GAME_SETTINGS)
    return
  }

  isLoadingGameSettings.value = true
  try {
    const settings = await apiGetGameSettings(authToken.value)
    savedGameSettings.value = cloneGameSettings(settings)
    applyGameSettings(settings)
  } catch (error) {
    savedGameSettings.value = cloneGameSettings(DEFAULT_GAME_SETTINGS)
    applyGameSettings(DEFAULT_GAME_SETTINGS)
    toast.add({
      title: 'Settings unavailable',
      description: error instanceof Error ? error.message : 'Using default game settings.',
      color: 'warning',
      duration: 4000
    })
  } finally {
    isLoadingGameSettings.value = false
  }
}

function resetGameSettingsForm() {
  applyGameSettings(DEFAULT_GAME_SETTINGS)
}

// For logged-in users: close discards unsaved changes.
// For guests: close keeps session changes (volatile persistence).
function closeCustomizationPanel() {
  if (isLoggedIn.value) {
    applyGameSettings(savedGameSettings.value)
  }
  showCustomizationPanel.value = false
}

async function saveGameSettings() {
  if (!authToken.value) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before saving game settings.',
      color: 'warning',
      duration: 5000
    })
    return
  }

  isSavingGameSettings.value = true
  try {
    const saved = await apiSaveGameSettings(authToken.value, gameSettings.value)
    savedGameSettings.value = cloneGameSettings(saved)
    applyGameSettings(saved)
    toast.add({
      title: 'Settings saved',
      description: 'Customization changes will apply to local games and newly created online rooms.',
      color: 'success',
      duration: 4000
    })
    showCustomizationPanel.value = false
  } catch (error) {
    toast.add({
      title: 'Save failed',
      description: error instanceof Error ? error.message : 'Could not save game settings.',
      color: 'error',
      duration: 6000
    })
  } finally {
    isSavingGameSettings.value = false
  }
}

const lobbyBackLabel = computed(() => {
  if (selectedMode.value === null) return 'Home'
  if (selectedMode.value === 'online' && onlineStep.value !== 'choose') return 'Online'
  return 'Modes'
})

// Expand / collapse animation hooks (height-based, works on any panel)
function beforeExpandEnter(el: Element) {
  const e = el as HTMLElement
  e.style.height = '0'
  e.style.opacity = '0'
  e.style.overflow = 'hidden'
}
function onExpandEnter(el: Element, done: () => void) {
  const e = el as HTMLElement
  requestAnimationFrame(() => {
    e.style.transition = 'height 0.22s ease, opacity 0.18s ease'
    e.style.height = e.scrollHeight + 'px'
    e.style.opacity = '1'
    setTimeout(done, 220)
  })
}
function afterExpandEnter(el: Element) {
  const e = el as HTMLElement
  e.style.height = ''
  e.style.opacity = ''
  e.style.overflow = ''
  e.style.transition = ''
}
function beforeExpandLeave(el: Element) {
  const e = el as HTMLElement
  e.style.height = e.offsetHeight + 'px'
  e.style.overflow = 'hidden'
}
function onExpandLeave(el: Element, done: () => void) {
  const e = el as HTMLElement
  requestAnimationFrame(() => {
    e.style.transition = 'height 0.18s ease, opacity 0.14s ease'
    e.style.height = '0'
    e.style.opacity = '0'
    setTimeout(done, 180)
  })
}
function afterExpandLeave(_el: Element) { /* element removed from DOM */ }

function selectMode(mode: 'local' | 'online' | 'tournament') {
  selectedMode.value = mode
  showCustomizationPanel.value = false
}

function backToModes() {
  closeCustomizationPanel()
  selectedMode.value = null
}

function backInOnline() {
  if (onlineStep.value !== 'choose') {
    closeCustomizationPanel()
    onlineStep.value = 'choose'
  } else {
    backToModes()
  }
}

function handleLobbyBack() {
  if (selectedMode.value === 'online' && onlineStep.value !== 'choose') {
    backInOnline()
  } else {
    backToModes()
  }
}

function resetOnlineSnapshot(nextRoomId: string | null) {
  onlineSnapshot.value = {
    connectionState: 'connecting',
    roomId: nextRoomId ?? '',
    playerNumber: null,
    connectedPlayers: 0,
    resumed: false,
    gameState: null,
    score: [0, 0],
    errorCode: null,
    errorMessage: null,
    infoMessage: null,
    matchEndReason: null
  }
}

function stopGame() {
  game?.stop()
  game = null
}

function resetLobbyState() {
  roomDraft.value = ''
  selectedMode.value = null
  onlineStep.value = 'choose'
  showCustomizationPanel.value = false
}

function handleVirtualKey(key: string, isDown: boolean) {
  if (game?.setVirtualKey) {
    game.setVirtualKey(key, isDown)
  }
}

async function mountGame() {
  stopGame()
  const nextRoomId = roomId.value

  if (showLobby.value) {
    return
  }

  // Clear any stale online error state before the next render so the
  // canvas mounts for newly selected room codes.
  if (nextRoomId) {
    resetOnlineSnapshot(nextRoomId)
  }

  await nextTick()
  if (!canvasRef.value) return

  if (!nextRoomId) {
    // Use gameSettings (not savedGameSettings) so guest volatile changes are respected
    const localGame = new LocalGame(
      canvasRef.value,
      gameSettings.value
    )
    game = localGame
    localGame.start()
    return
  }

  if (!authToken.value) {
    onlineSnapshot.value = {
      ...onlineSnapshot.value,
      connectionState: 'error',
      errorCode: 'AUTH_REQUIRED',
      errorMessage: 'Login required for online mode.',
      infoMessage: null
    }
    return
  }

  const onlineGame = new OnlineGame({
    canvas: canvasRef.value,
    roomId: nextRoomId,
    token: authToken.value,
    onUpdate: (snapshot) => {
      onlineSnapshot.value = snapshot
    }
  })
  game = onlineGame
  onlineGame.start()
}

function normalizeRoomCode(value: string): string {
  return value
    .toUpperCase()
    .replace(/[^A-Z0-9]/g, '')
    .slice(0, 4)
}

function onRoomInput(event: Event) {
  const target = event.target as HTMLInputElement
  const normalized = normalizeRoomCode(target.value)
  roomDraft.value = normalized
  if (target.value !== normalized) {
    target.value = normalized
  }
}

async function startLocalGame() {
  await router.push({ path: '/game', query: { mode: 'local' } })
}

async function createRoom() {
  if (!authToken.value) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before creating an online room.',
      color: 'warning'
    })
    return
  }

  try {
    const result = await apiCreateGameRoom(authToken.value)
    roomDraft.value = result.roomCode

    toast.add({
      title: result.created ? 'Room created' : 'Open room reused',
      description: `Room ${result.roomCode}`,
      color: 'success',
      duration: 3000
    })

    await router.push({
      path: '/game',
      query: { room: result.roomCode }
    })
  } catch (error) {
    toast.add({
      title: 'Room creation failed',
      description: error instanceof Error ? error.message : 'Could not create room.',
      color: 'error',
      duration: 6000
    })
  }
}

async function joinOnlineRoom() {
  const nextRoomId = normalizeRoomCode(roomDraft.value)
  roomDraft.value = nextRoomId
  if (!ROOM_CODE_PATTERN.test(nextRoomId)) {
    toast.add({
      title: 'Invalid room code',
      description: 'Room code must be 4 uppercase letters or numbers.',
      color: 'warning',
      duration: 4000
    })
    return
  }

  if (!isLoggedIn.value) {
    toast.add({
      title: 'Login required',
      description: 'You need to log in before joining an online room.',
      color: 'warning',
      duration: 5000
    })
    return
  }

  await router.push({
    path: '/game',
    query: { room: nextRoomId }
  })
}

async function leaveRoom() {
  await router.push({ path: '/game' })
}

async function goToLogin() {
  await router.push({
    path: '/login',
    query: { redirect: authRedirectPath.value }
  })
}

async function goToSignup() {
  await router.push({
    path: '/signup',
    query: { redirect: authRedirectPath.value }
  })
}

function legacyCopyToClipboard(value: string): boolean {
  const textarea = document.createElement('textarea')
  textarea.value = value
  textarea.setAttribute('readonly', 'true')
  textarea.style.position = 'fixed'
  textarea.style.top = '-9999px'
  textarea.style.left = '-9999px'
  textarea.style.opacity = '0'
  document.body.appendChild(textarea)

  try {
    textarea.focus()
    textarea.select()
    textarea.setSelectionRange(0, textarea.value.length)
    return document.execCommand('copy')
  } catch {
    return false
  } finally {
    document.body.removeChild(textarea)
  }
}

async function copyToClipboard(value: string, successTitle: string) {
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(value)
    } else if (!legacyCopyToClipboard(value)) {
      throw new Error('Clipboard API unavailable')
    }
    toast.add({
      title: successTitle,
      description: value,
      color: 'success',
      duration: 2500
    })
  } catch {
    if (legacyCopyToClipboard(value)) {
      toast.add({
        title: successTitle,
        description: value,
        color: 'success',
        duration: 2500
      })
      return
    }
    toast.add({
      title: 'Copy failed',
      description: 'Clipboard access is unavailable in this browser or context.',
      color: 'error',
      duration: 5000
    })
  }
}

async function copyRoomLink() {
  if (!roomId.value) return
  const roomUrl = `${window.location.origin}/game?room=${encodeURIComponent(roomId.value)}`
  await copyToClipboard(roomUrl, 'Room link copied')
}

async function copyRoomCode() {
  if (!roomId.value) return
  await copyToClipboard(roomId.value, 'Room code copied')
}

async function loadTournamentPanel(silent = false) {
  if (silent) {
    isTournamentRefreshing.value = true
  } else {
    isLoadingTournaments.value = true
  }
  tournamentLoadError.value = null

  try {
    const token = authToken.value || undefined
    const list = await apiListTournaments(token)

    // Fetch detail only for registered + in_progress tournaments (only ones that can have a match_id)
    const needDetail = list.filter(t => t.is_registered && t.status === 'in_progress')
    const detailMap = new Map<number, Awaited<ReturnType<typeof apiGetTournament>> | null>()
    await Promise.all(
      needDetail.map(async (t) => {
        try {
          const detail = await apiGetTournament(t.id, token)
          detailMap.set(t.id, detail)
        } catch {
          detailMap.set(t.id, null)
        }
      })
    )

    const myId = userStore.getUser?.id
    const newUrgent: UrgentMatch[] = []
    const newRegistered: TournamentSummary[] = []

    for (const t of list) {
      if (!t.is_registered) continue
      if (t.status === 'finished') continue

      if (t.status === 'in_progress') {
        const detail = detailMap.get(t.id)
        const myEntry = myId != null ? detail?.entries.find(e => e.user.id === myId) : undefined
        if (myEntry?.status === 'assigned' && myEntry.match_id !== null) {
          newUrgent.push({ tournamentId: t.id, tournamentName: t.name, matchId: myEntry.match_id })
        } else {
          newRegistered.push(t)
        }
      } else {
        // open + registered → waiting to start
        newRegistered.push(t)
      }
    }

    urgentMatches.value = newUrgent
    registeredTournaments.value = newRegistered
    availableTournaments.value = list.filter(t => !t.is_registered && t.can_register && t.status === 'open')
  } catch (err) {
    tournamentLoadError.value = err instanceof Error ? err.message : 'Could not load tournaments.'
  } finally {
    isLoadingTournaments.value = false
    isTournamentRefreshing.value = false
  }
}

async function unregisterTournament(id: number) {
  if (!authToken.value) return
  isUnregisteringTournamentId.value = id
  try {
    await apiUnregisterTournament(id, authToken.value)
    toast.add({
      title: 'Unregistered',
      description: 'You have left the tournament.',
      color: 'success',
      duration: 3000
    })
    await loadTournamentPanel(true)
  } catch (err) {
    toast.add({
      title: 'Could not unregister',
      description: err instanceof Error ? err.message : 'Try again.',
      color: 'error',
      duration: 5000
    })
  } finally {
    isUnregisteringTournamentId.value = null
  }
}

async function joinTournament(id: number) {
  if (!authToken.value) return
  isJoiningTournamentId.value = id
  try {
    await apiRegisterTournament(id, authToken.value)
    toast.add({
      title: 'Registered',
      description: 'You have joined the tournament.',
      color: 'success',
      duration: 3000
    })
    await loadTournamentPanel(true)
  } catch (err) {
    toast.add({
      title: 'Could not join tournament',
      description: err instanceof Error ? err.message : 'Try again.',
      color: 'error',
      duration: 5000
    })
  } finally {
    isJoiningTournamentId.value = null
  }
}

async function playTournamentMatch(matchId: number) {
  if (!authToken.value) return
  isLaunchingTournamentMatch.value = matchId
  try {
    const payload = await apiCreateTournamentMatchRoom(matchId, authToken.value)
    await router.push({ path: '/game', query: { room: payload.room_code } })
  } catch (err) {
    toast.add({
      title: 'Could not open match room',
      description: err instanceof Error ? err.message : 'Try again.',
      color: 'error',
      duration: 5000
    })
    isLaunchingTournamentMatch.value = null
  }
}

function restoreLobbySubview() {
  const lobby = route.query.lobby
  if (typeof lobby === 'string') {
    if (lobby === 'local') {
      selectedMode.value = 'local'
      onlineStep.value = 'choose'
    } else if (lobby === 'online') {
      selectedMode.value = 'online'
      onlineStep.value = 'choose'
    } else if (lobby === 'online-host') {
      selectedMode.value = 'online'
      onlineStep.value = 'host'
    } else if (lobby === 'online-join') {
      selectedMode.value = 'online'
      onlineStep.value = 'join'
    } else if (lobby === 'tournament') {
      selectedMode.value = 'tournament'
      onlineStep.value = 'choose'
    }
  }
}

onMounted(() => {
  if (typeof window !== 'undefined') {
    isTouchDevice.value = window.matchMedia('(pointer: coarse)').matches || (navigator.maxTouchPoints || 0) > 0
  }

  // Restore lobby sub-view when returning from auth or /how-to-play via ?lobby=
  restoreLobbySubview()

  void (async () => {
    await userStore.setTokenRetrieveProfile()
    await loadGameSettings()
    await mountGame()
  })()
})

onUnmounted(() => {
  stopGame()
})

watch(selectedMode, (val) => {
  if (val === 'tournament' && isLoggedIn.value) {
    void loadTournamentPanel(false)
  }
})

watch(roomId, () => {
  if (showLobby.value) {
    resetLobbyState()
  }
  void mountGame()
})

watch(isLocalMode, () => {
  if (showLobby.value) {
    resetLobbyState()
  }
  void mountGame()
})
</script>

<style scoped>
.game-page {
  --page-bg: #f6f8fc;
  --surface-border: #d8deec;
  --surface-border-strong: #ccd6e4;
  --surface-border-accent: #d2d9e8;
  --surface-bg: rgba(255, 255, 255, 0.92);
  --surface-bg-soft: rgba(248, 250, 252, 0.96);
  --surface-bg-strong: rgba(244, 247, 252, 0.98);
  --text-body: #475467;
  --text-heading: #182130;
  --text-subtle: #7f8aa3;
  --text-link: #2563eb;
  --text-link-hover: #1d4ed8;
  --control-border: #ccd6e4;
  --control-bg: #eef2ff;
  --control-text: #243041;
  --button-border: #ccd6e4;
  --button-bg: #e9efff;
  --button-hover: #dbe4ff;
  --button-text: #243041;
  --danger-border: #d7a2af;
  --danger-bg: #fff1f2;
  --danger-bg-hover: #ffe4e8;
  --danger-text: #9f1239;
  --status-muted: #64748b;
  --status-label-text: #7f8aa3;
  --notice-text: #667085;
  --error-text: #b42318;
  --controls-text: #667085;
  --controls-label-text: #7f8aa3;
  --popup-shadow: 0 14px 40px rgba(15, 23, 42, 0.12);
  --backdrop-bg: rgba(15, 23, 42, 0.14);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  background: var(--page-bg);
  gap: 20px;
  padding: 16px;
  box-sizing: border-box;
}

.game-page-dark {
  --page-bg: #05050a;
  --surface-border: #1a1a2e;
  --surface-border-strong: #252540;
  --surface-border-accent: #272749;
  --surface-bg: rgba(12, 12, 20, 0.92);
  --surface-bg-soft: rgba(8, 8, 14, 0.85);
  --surface-bg-strong: rgba(10, 10, 18, 0.98);
  --text-body: #c8c8e8;
  --text-heading: #f4f4ff;
  --text-subtle: #6e6ea0;
  --text-link: rgba(191, 219, 254, 0.92);
  --text-link-hover: #f8fbff;
  --control-border: #252540;
  --control-bg: #111120;
  --control-text: #d8d8f0;
  --button-border: #2e2e56;
  --button-bg: #1d1d38;
  --button-hover: #26264a;
  --button-text: #f0f0ff;
  --danger-border: #74313c;
  --danger-bg: #2b1318;
  --danger-bg-hover: #38171e;
  --danger-text: #ffdbe0;
  --status-muted: #7d7da8;
  --status-label-text: #7070a0;
  --notice-text: #9b9bc7;
  --error-text: #ff8d8d;
  --controls-text: #6e6ea0;
  --controls-label-text: #54547a;
  --popup-shadow: 0 14px 40px rgba(0, 0, 0, 0.45);
  --backdrop-bg: rgba(2, 6, 23, 0.36);
}

/* ── Lobby card ─────────────────────────────────────────────── */

.lobby-card {
  position: relative;
  width: min(540px, 100%);
  padding: 24px;
  border: 1px solid var(--surface-border);
  border-radius: 12px;
  background: var(--surface-bg);
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: var(--text-body);
  font-family: monospace;
}

.lobby-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.lobby-topbar-spacer {
  width: 72px;
}

.lobby-eyebrow {
  margin: 0;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  font-size: 12px;
  color: var(--text-subtle);
}

/* ── Mode tiles ─────────────────────────────────────────────── */

.lobby-title {
  margin: 0;
  font-size: 22px;
  color: var(--text-heading);
  text-align: center;
}

.mode-tiles {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}

.mode-tiles-sm {
  grid-template-columns: repeat(2, 1fr);
}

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
  text-decoration: none;
  transition: background 0.12s ease, border-color 0.12s ease;
}

.mode-tile:hover {
  background: var(--button-hover);
  border-color: var(--control-border);
}

.mode-tile-label {
  font-size: 15px;
  font-weight: 600;
}

.mode-tile-hint {
  font-size: 11px;
  color: var(--text-subtle);
  text-transform: uppercase;
  letter-spacing: 0.06em;
}

/* ── Sub-view ───────────────────────────────────────────────── */

.subview-body {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.subview-title {
  margin: 0;
  font-size: 20px;
  color: var(--text-heading);
}

.subview-tldr {
  margin: 0;
  color: var(--text-body);
  font-size: 13px;
  line-height: 1.7;
}

.subview-readmore {
  display: inline-flex;
  align-self: flex-start;
  color: var(--text-link);
  font-size: 13px;
  text-decoration: none;
}

.subview-readmore:hover {
  color: var(--text-link-hover);
  text-decoration: underline;
}

.subview-note {
  margin: 0;
  color: var(--text-subtle);
  font-size: 12px;
  font-style: italic;
}

/* ── Customization collapsible ──────────────────────────────── */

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

.custom-toggle:hover {
  background: var(--button-hover);
}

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

/* ── Shared button styles ───────────────────────────────────── */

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

.lobby-button:hover {
  background: var(--button-hover);
}

.lobby-button:disabled {
  cursor: not-allowed;
  opacity: 0.45;
}

.lobby-button-secondary {
  background: transparent;
}

.lobby-button-danger {
  border-color: var(--danger-border);
  background: var(--danger-bg);
  color: var(--danger-text);
}

.lobby-button-danger:hover {
  background: var(--danger-bg-hover);
}

.lobby-cta {
  align-self: flex-end;
  padding: 11px 22px;
  font-size: 14px;
}

.lobby-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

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

.lobby-room-form {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

/* ── Settings panel (sliders, colors, preview) ──────────────── */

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

.settings-range {
  width: 100%;
}

.settings-value {
  color: var(--button-text);
  font-size: 14px;
}

.settings-field-color {
  justify-content: space-between;
}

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
  top: 0;
  bottom: 0;
  left: 50%;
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
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  border-radius: 999px;
}

/* ── In-game ────────────────────────────────────────────────── */

.game-topbar {
  width: min(800px, 100%);
  display: flex;
  align-items: center;
  gap: 12px;
}

.room-pill {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 12px;
  border: 1px solid var(--surface-border);
  border-radius: 999px;
  background: var(--surface-bg);
  font-family: monospace;
  font-size: 13px;
  color: var(--text-body);
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.room-pill-code {
  font-weight: 700;
  letter-spacing: 0.1em;
  color: var(--text-heading);
}

.room-pill-sep {
  color: var(--text-subtle);
}

.room-pill-status {
  color: var(--text-subtle);
  text-transform: uppercase;
  font-size: 11px;
  letter-spacing: 0.08em;
}

.room-pill-btn {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  border: 1px solid var(--control-border);
  border-radius: 6px;
  background: transparent;
  color: var(--control-text);
  font-family: monospace;
  font-size: 11px;
  cursor: pointer;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
  -webkit-tap-highlight-color: transparent;
}

.room-pill-btn:hover {
  background: var(--button-hover);
}

.room-pill-btn-danger {
  border-color: var(--danger-border);
  color: var(--danger-text);
}

.room-pill-btn-danger:hover {
  background: var(--danger-bg);
}

.auth-room-card {
  width: min(480px, 100%);
  padding: 22px 24px;
  border: 1px solid var(--surface-border-strong);
  border-radius: 10px;
  background: var(--surface-bg);
  color: var(--text-body);
  font-family: monospace;
  text-align: center;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.auth-room-title {
  margin: 0 0 8px;
  color: var(--text-heading);
  font-size: 18px;
}

.auth-room-description {
  margin: 0;
  color: var(--text-body);
  line-height: 1.5;
}

.auth-room-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 10px;
  margin-top: 16px;
}

.room-panel {
  width: min(800px, 100%);
  padding: 12px 16px;
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  background: var(--surface-bg);
  color: var(--text-body);
  font-family: monospace;
  text-align: center;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.room-panel-title {
  margin: 0 0 4px;
  color: var(--text-heading);
  font-size: 14px;
}

.room-panel-description {
  margin: 0;
  color: var(--text-body);
  font-size: 13px;
  line-height: 1.5;
}

.status-label {
  color: var(--status-label-text);
  text-transform: uppercase;
  letter-spacing: 0.08em;
}

.game-canvas {
  display: block;
  width: min(800px, 100%);
  aspect-ratio: 800 / 600;
  border: 1px solid var(--surface-border);
  border-radius: 6px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.notice {
  color: var(--notice-text);
  font-family: monospace;
  font-size: 13px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.notice-error {
  color: var(--error-text);
}

.controls {
  display: flex;
  align-items: center;
  gap: 20px;
  color: var(--controls-text);
  font-family: monospace;
  font-size: 13px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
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
  color: var(--controls-label-text);
}

.controls-separator {
  width: 1px;
  height: 32px;
  background: var(--button-hover);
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

.mobile-controls-wrapper {
  width: min(800px, 100%);
  margin-top: 10px;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
}

.mobile-controls-row {
  display: flex;
  justify-content: space-between;
  align-items: stretch;
  gap: 10px;
  width: 100%;
}

.mobile-controls-col {
  display: flex;
  flex-direction: column;
  gap: 10px;
  flex: 1;
}

.mobile-controls-center {
  flex: 0 1 auto;
  justify-content: center;
}

.mobile-btn {
  flex: 1;
  min-height: 64px;
  padding: 10px;
  border: 1px solid var(--control-border);
  border-radius: 8px;
  background: var(--surface-bg);
  color: var(--text-heading);
  font-family: monospace;
  font-size: 16px;
  font-weight: bold;
  touch-action: none;
  user-select: none;
  -webkit-user-select: none;
  -webkit-touch-callout: none;
  -webkit-tap-highlight-color: transparent;
  cursor: pointer;
}

.mobile-btn:active {
  background: var(--button-hover);
}

@media (max-width: 480px) {
  .mode-tiles {
    grid-template-columns: 1fr;
  }

  .mode-tiles-sm {
    grid-template-columns: 1fr;
  }

  .controls {
    flex-direction: column;
  }

  .controls-separator {
    width: 100%;
    height: 1px;
  }

  .room-pill {
    flex-wrap: wrap;
    border-radius: 10px;
  }
}

/* ── Tournament sub-view ────────────────────────────────────── */

.tournament-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.tournament-header .subview-title {
  margin: 0;
}

.refresh-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 28px;
  height: 28px;
  padding: 0;
  border: 1px solid var(--surface-border);
  border-radius: 6px;
  background: transparent;
  color: var(--text-subtle);
  cursor: pointer;
  flex-shrink: 0;
  transition: background 0.1s ease, color 0.1s ease;
}

.refresh-btn:hover {
  background: var(--button-hover);
  color: var(--text-heading);
}

.refresh-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

@keyframes spin {
  from { transform: rotate(0deg); }
  to   { transform: rotate(360deg); }
}

.spin {
  animation: spin 0.7s linear infinite;
}

.tournament-error {
  margin: 0;
  color: var(--error-text);
  font-size: 13px;
}

.tourney-section {
  border: 1px solid var(--surface-border);
  border-radius: 10px;
  overflow: hidden;
}

.tourney-section-toggle {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  padding: 10px 14px;
  border: none;
  background: var(--surface-bg-soft);
  color: var(--text-body);
  font-family: monospace;
  font-size: 13px;
  cursor: pointer;
  text-align: left;
}

.tourney-section-toggle:hover {
  background: var(--button-hover);
}

.tourney-section-label {
  display: flex;
  align-items: center;
  gap: 7px;
  min-width: 0;
}

.tourney-count {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  padding: 0 5px;
  height: 18px;
  border-radius: 999px;
  border: 1px solid var(--surface-border);
  background: var(--surface-bg);
  color: var(--text-subtle);
  font-size: 11px;
  line-height: 1;
  flex-shrink: 0;
}

.tourney-count-urgent {
  border-color: var(--danger-border);
  background: var(--danger-bg);
  color: var(--danger-text);
}

.tourney-section-body {
  display: flex;
  flex-direction: column;
  gap: 0;
  border-top: 1px solid var(--surface-border);
  background: var(--surface-bg);
  max-height: 220px;
  overflow-y: auto;
}

.tourney-empty {
  margin: 0;
  padding: 12px 14px;
  color: var(--text-subtle);
  font-size: 12px;
  font-style: italic;
}

.tourney-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 10px 14px;
  border-bottom: 1px solid var(--surface-border);
}

.tourney-row:last-child {
  border-bottom: none;
}

.tourney-row-urgent {
  background: var(--danger-bg);
}

.tourney-row-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.tourney-row-name {
  color: var(--text-heading);
  font-size: 13px;
  font-weight: 600;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.tourney-name-link {
  text-decoration: none;
}

.tourney-name-link:hover {
  text-decoration: underline;
  color: var(--text-link);
}

.tourney-row-meta {
  color: var(--text-subtle);
  font-size: 11px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.tourney-row-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-shrink: 0;
}

.tourney-link {
  padding: 4px 10px;
  border: 1px solid var(--control-border);
  border-radius: 6px;
  background: transparent;
  color: var(--text-subtle);
  font-family: monospace;
  font-size: 11px;
  text-decoration: none;
  cursor: pointer;
  white-space: nowrap;
}

.tourney-link:hover {
  background: var(--button-hover);
  color: var(--text-heading);
}

.tourney-play-btn {
  padding: 5px 12px;
  font-size: 12px;
}

.tourney-btn-danger {
  border-color: var(--danger-border);
  background: var(--danger-bg);
  color: var(--danger-text);
}

.tourney-btn-danger:hover:not(:disabled) {
  background: var(--danger-bg-hover);
}
</style>
