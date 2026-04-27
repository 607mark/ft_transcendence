# ft_transcendence — Project Requirements (Scoped)

This file summarizes the subject requirements and narrows them to our current project scope based on `ft_transcendence.pdf` and the marked choices.

## Current Scope Decisions
- Backend framework: Django.
- Frontend framework: Svelte OR React OR Vue (final choice TBD).
- CSS framework/styling solution: TBD.
- Database: required by subject; choice TBD (current repo uses Postgres in docker-compose).

## Mandatory Part

### General Requirements
- The project must be a web application with a frontend, backend, and a database.
- Git must be used with clear and meaningful commit messages.
- Repository must show commits from all team members and proper work distribution.
- Deployment must use containerization (Docker/Podman/etc.) and run with a single command.
- Must be compatible with the latest stable Google Chrome.
- No warnings or errors should appear in the browser console.
- Must include accessible Privacy Policy and Terms of Service pages with relevant content.
  - Pages must be easy to access from the app (e.g., footer links).
  - Pages must not be placeholders or empty.
  - Missing or inadequate pages cause project rejection.
- Multi-user support is mandatory.
  - Multiple users can be logged in and active simultaneously.
  - Concurrent actions must be handled properly.
  - Real-time updates reflected across users when applicable.
  - No data corruption or race conditions.

### Technical Requirements
- Frontend must be clear, responsive, and accessible across devices.
- Use a CSS framework or styling solution.
- Credentials must be stored in local `.env` (git-ignored) and `.env.example` provided.
- Database must have a clear schema and well-defined relations.
- Basic user management is required.
  - Secure sign-up and login.
  - At minimum: email/password auth with proper hashing and salting.
- Validate all forms and user inputs on both frontend and backend.
- Backend must use HTTPS everywhere.
- Framework definition (from subject):
  - Frontend frameworks: React, Vue, Angular, Svelte, Next.js.
  - Backend frameworks: Express, Fastify, NestJS, Django, Flask, Ruby on Rails.
  - Not frameworks: jQuery, Lodash, Axios.

## Module System
- Need 14 total points to pass.
- Major = 2 points, Minor = 1 point.
- Only fully functional, demoable modules count.

## Chosen Modules and Requirements

### Web
- Major (+2): Use a framework for both frontend and backend.
  - Use a frontend framework (React, Vue, Angular, Svelte, etc.).
  - Use a backend framework (Express, NestJS, Django, Flask, Ruby on Rails, etc.).
  - Full-stack frameworks (Next.js, Nuxt.js, SvelteKit) count as both if both frontend and backend capabilities are used.
- Major (+2): Implement real-time features using WebSockets or similar.
  - Real-time updates across clients.
  - Handle connection/disconnection gracefully.
  - Efficient message broadcasting.
- Major (+2): Allow users to interact with other users.
  - Basic chat system (send/receive).
  - Profile system (view user info).
  - Friends system (add/remove friends, see friends list).
<!-- NOT CLAIMED — Public API module was considered but API key auth and rate limiting were not implemented.
- Major (+2): Public API to interact with the database.
  - Secured API key and rate limiting.
  - Documentation.
  - At least 5 endpoints including GET/POST/PUT/DELETE /api/{something}.
-->
- Minor (+1): Use an ORM for the database.
  - Django ORM is used throughout — models, querysets, migrations, and relations are all handled via the ORM with no raw SQL.

### User Management
- Major (+2): Standard user management and authentication.
  - Users can update profile information.
  - Users can upload an avatar (default if none provided).
  - Users can add friends and see their online status.
  - Users have a profile page displaying their information.
- Minor (+1): Game statistics and match history (requires a game).
  - Track stats (wins, losses, ranking, level, etc.).
  - Display match history (1v1 games, dates, results, opponents).
  - Show derived achievements and progression (computed from match and tournament records, not stored in a separate table).
  - Leaderboard integration.
- Minor (optional, +1): OAuth 2.0 (Google, GitHub, 42, etc.).
- Minor (optional, +1): 2FA (Two-Factor Authentication).

### Accessibility and Internationalization
- Minor (+1): Support for additional browsers.
  - Full compatibility with at least 2 additional browsers (Firefox, Safari, Edge, etc.).
  - Test and fix all features in each browser.
  - Document any browser-specific limitations.
  - Consistent UI/UX across all supported browsers.

### Gaming and User Experience
- Major (+2): Complete web-based game where users can play against each other.
  - Real-time multiplayer (e.g., Pong, Chess, Tic-Tac-Toe, card games).
  - Live matches.
  - Clear rules and win/loss conditions.
  - Game can be 2D or 3D.
- Major (+2): Remote players.
  - Two players on separate computers play the same game in real time.
  - Handle network latency and disconnections gracefully.
  - Smooth user experience for remote gameplay.
  - Reconnection logic.
- Major (optional, +2): Multiplayer game (more than two players).
  - Support three or more players simultaneously.
  - Fair gameplay mechanics for all participants.
  - Proper synchronization across all clients.
- Minor (+1): Tournament system.
  - Clear matchup order and bracket system.
  - Track who plays against whom.
  - Matchmaking system for tournament participants.
  - Tournament registration and management.
- Minor (+1): Game customization options.
  - Power-ups, attacks, or special abilities.
  - Different maps or themes.
  - Customizable game settings.
  - Default options must be available.

### Dependencies for Chosen Modules
- A functional game is required before claiming:
  - Game statistics and match history.
  - Tournament system.
  - Game customization options.
  - Multiplayer 3+ (optional).
- Tournament system depends on a playable game for registration and match flow.
- Multiplayer 3+ depends on the base game and proper synchronization across clients.

## Points Total
- Total: 18 points (6 majors × 2 + 6 minors × 1).

## Out of Scope (Not Selected Modules)
- Accessibility and Internationalization modules (WCAG, i18n, RTL) — except additional browser support, which is now in scope.
- Artificial Intelligence modules (AI opponent, RAG, LLM interface, recommendations, etc.).
- Cybersecurity module (WAF/ModSecurity + HashiCorp Vault).
- DevOps modules (ELK, Prometheus/Grafana, microservices, backups).
- Data and Analytics modules.
- Blockchain modules.
- Modules of choice.

## README Requirements (Mandatory Sections)
A `README.md` at repo root must include:
- First line (italicized): `This project has been created as part of the 42 curriculum by <login1>[, <login2>[, <login3>[...]].`
- Description section: project name, goal, overview, key features.
- Instructions section: prerequisites, setup, `.env` configuration, and step-by-step run instructions.
- Resources section: references + how AI was used (tasks/parts).
- Additional required sections for this activity:
  - Team Information: roles and responsibilities for each member.
  - Project Management: how work was organized; tools used; comms channels.
  - Technical Stack: frontend framework, backend framework, database and justification, other tech and major choices.
  - Database Schema: structure + relations + key fields/types.
  - Features List: all features, owner(s), and short description.
  - Modules: list of modules, point calculation, justification for each, how implemented, who worked on each.
  - Individual Contributions: detailed breakdown per team member, challenges and resolutions.
- README must be clear, complete, professional, and honest about contributions.

## Evaluation Notes
- Evaluation may include a quick modification request (small change or feature).
- All team members should be able to explain the project and their contributions.
