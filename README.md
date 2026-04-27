*This project has been created as part of the 42 curriculum by wweerasi, gorg, mbutuzov, mshabano, aapadill.*

# Pong Hub

## Description
Pong Hub is a full-stack web application built around a real-time multiplayer Pong experience. The project combines authentication, social features, matchmaking, tournaments, customization, and statistics in a single browser-based platform.

Goal:
- deliver a complete web Pong platform that supports local play, online real-time matches, tournaments, player profiles, chat, friends, and persistent match tracking.

Key features:
- browser-based local and online Pong
- user accounts, profiles, avatars, and friends
- direct chat between users
- tournament creation, registration, bracket display, and progression
- match history, leaderboard, derived achievements, and progression
- game customization and persistent player settings
- HTTPS via nginx and a Docker-based development setup

## Team Information
| Member | Role(s) | Responsibilities |
|---|---|---|
| `wweerasi` | Developer | Developed the core game logic and led the frontend game implementation (rendering, gameplay UI, and interactions). |
| `gorg` | Developer, Backend Architect| Made key backend stack decisions and implemented infrastructure-related work (deployment/dev tooling, services, and integration support). |
| `mbutuzov` | Developer, Scrum Master | Scrum Master responsibilities (planning, weekly coordination, and ticket tracking) while contributing to frontend development tasks. |
| `mshabano` | Developer, Frontend Architect | Made key frontend architecture decisions and contributed significantly to frontend development and implementation. |
| `aapadill` | Developer, Product Owner | Helped define priorities, validate feature scope, and contributed implementation work across the product. |

## Project Management
- Work organization: the team planned the project during the first week, split delivery into weekly tickets, and used those tickets to drive implementation through the rest of the project.
- Planning model: weekly standups, shared backlog review, feature branches, pull requests, and group review before merge.
- Task tracking: GitHub Projects and GitHub pull requests.
- Communication: Slack for normal team coordination and WhatsApp for urgent communication.
- Delivery structure: work followed the ticket plan documented in `docs/plan.md` (`W1-*` to `W4-*`).

## Instructions
### Prerequisites
- Docker
- Docker Compose
- port `8443` available locally (nginx entry point)
- a local `.env` file based on `.env.example`

### Run the project
#### Option A (recommended): via Makefile
The repository includes a `Makefile` that wraps common Docker Compose tasks.

- First-time setup + start (creates `.env` from `.env.example` if missing, can also use ```make .env```):
  ```bash
  make up
  ```
- Stop containers (without removing them):
  ```bash
  make stop
  ```
- Tear down containers:
  ```bash
  make down
  ```
- Rebuild images from scratch:
  ```bash
  make build
  ```
- Restart the full stack:
  ```bash
  make restart
  ```
- Show running services:
  ```bash
  make ps
  ```
- Cleanup Docker resources:
  ```bash
  make clean     # docker system prune -f (after bringing stack down)
  make fclean    # + remove volumes/orphans and local images
  ```

#### Option B: directly via Docker Compose
1. Create the environment file:
   ```bash
   cp .env.example .env
   ```
2. Review at least these values in `.env`:
   - `DJANGO_SECRET_KEY`
   - `DATABASE_NAME`
   - `DATABASE_USERNAME`
   - `DATABASE_PASSWORD`
   - `DJANGO_SUPERUSER_USERNAME`
   - `DJANGO_SUPERUSER_EMAIL`
   - `DJANGO_SUPERUSER_PASSWORD`
3. Start the stack:
   ```bash
   docker compose up --build
   ```
4. Open the application:
   - main app: `https://localhost:8443`
   - Django admin: `https://localhost:8443/admin`

### Notes
- database migrations run automatically through the `migrate` service
- the Django superuser is bootstrapped automatically from `DJANGO_SUPERUSER_*` values in `.env`
- the main evaluator-facing entry point is nginx over HTTPS on port `8443`

## Technical Stack
### Frontend
- Nuxt 4
- Vue 3
- TypeScript
- Nuxt UI
- Pinia
- Tailwind CSS

### Backend
- Django 4.2
- Django REST Framework
- Django Channels / Daphne

### Database
- PostgreSQL 17

Why PostgreSQL:
- strong relational integrity for users, friendships, chat, matches, tournaments, and stats
- good support for constraints and indexed query paths
- `jsonb` support for flexible game settings storage

### Other significant technologies
- nginx as reverse proxy and HTTPS entry point
- Pillow for avatar validation and processing
- Docker Compose for reproducible local setup

Major technical choices:
- Nuxt + Django split instead of a monolith: clear separation between frontend UI and backend API/game logic
- server-authoritative multiplayer: game state and match results are controlled on the backend, which reduces cheating and keeps tournament/online results consistent
- PostgreSQL: chosen over lighter alternatives because the project is relational and constraint-heavy

## Database Schema
Visual references:
- ERD overview: `docs/db/erd/all.pdf`
- data dictionary: `docs/db/data_dictionary.md`

Core structure:
- `users` ↔ `profiles`: one-to-one player identity and profile data
- `friendships`: directed relationship records with `pending / accepted / rejected`
- `chat_threads`, `chat_participants`, `chat_messages`: direct chat model
- `game_settings`: persisted player customization/settings payloads
- `matches` ↔ `match_participants`: persisted online and tournament match results
- `user_stats`: aggregated totals for leaderboard and progression
- `tournaments` ↔ `tournament_entries`: tournament registration and bracket progression

Key fields and types:
- primary keys: mostly `bigint`
- relationship fields: foreign keys between users, matches, settings, and tournaments
- enum-like status fields stored as `varchar`
- customizable settings stored in `jsonb`
- timestamps stored with timezone where relevant

## Features List
| Feature | What it does | Team member(s) |
|---|---|---|
| Authentication | Signup, login, logout, token-based session flow. | `gorg`, `mbutuzov` |
| Profile management | Update display name, bio, avatar, view public profile pages, and see online/last-seen presence status. | `aapadill`, `mbutuzov`, `mshabano` |
| Friends system | Send, accept, reject, cancel, and remove friend relationships. | `aapadill`, `mshabano` |
| Chat | Direct messaging between users with persistent message history. | `aapadill`, `gorg`, `mshabano` |
| Pong | Two-player local match in the browser. Real-time remote match with reconnect/disconnect handling. | `aapadill`, `wweerasi` |
| Tournaments | Registration, bracket generation, assigned match flow, and progression. | `aapadill`, `mbutuzov` |
| Game customization | Persisted game settings and frontend customization UI. | `aapadill`, `wweerasi` |
| Stats page | Leaderboard, match history, derived achievements (computed from match and tournament data), and progression. | `aapadill`, `mbutuzov`, `mshabano` |
| Compliance pages | Rules, Privacy Policy, and Terms of Service. | `gorg` |

## Modules

### Framework for frontend and backend
- Type / points: `Major` / `2`
- Justification: A framework-based stack was necessary to move quickly while keeping routing, state, API structure, and deployment consistent.
- Implementation: Implemented with Nuxt on the frontend and Django + DRF on the backend.
- Team member(s): `gorg`, `mbutuzov` , `mshabano`

### Real-time features
- Type / points: `Major` / `2`
- Justification: Real-time communication is core to online Pong and presence-sensitive multiplayer flows.
- Implementation: Implemented with Django Channels/WebSockets, server-authoritative game state, disconnect handling, and reconnection logic.
- Team member(s): `aapadill`, `gorg`

### User interaction system
- Type / points: `Major` / `2`
- Justification: Social interaction is part of the platform, not just the game.
- Implementation: Implemented with profiles, friends, public profile pages, and direct chat between users.
- Team member(s): `aapadill`, `mbutuzov`, `mshabano`

### Standard user management and authentication
- Type / points: `Major` / `2`
- Justification: User identity, profile management, and session security are foundational to every other feature.
- Implementation: Implemented with signup/login/logout, editable profiles, avatars, friend relationships, and online status handling.
- Team member(s): `aapadill`, `gorg`, `mbutuzov`, `mshabano`

### Game statistics and match history
- Type / points: `Minor` / `1`
- Justification: Persistent stats make the game progress measurable and support competition.
- Implementation: Implemented with persisted match records, aggregated stats, leaderboard modes, history, and derived achievements/progression.
- Team member(s): `aapadill`, `gorg`, `mbutuzov`

### ORM
- Type / points: `Minor` / `1`
- Justification: Using an ORM keeps the data model consistent, maintainable, and aligned with the relational nature of the project.
- Implementation: Implemented with Django ORM models, querysets, migrations, relations, and constraints across users, game, chat, and tournament features.
- Team member(s): `aapadill`, `gorg`

### Complete web-based game
- Type / points: `Major` / `2`
- Justification: The project’s core deliverable is a complete browser-based Pong game.
- Implementation: Implemented as a playable Pong experience with clear rules, scoring, win/loss conditions, and browser rendering.
- Team member(s): `aapadill`, `wweerasi`

### Remote players
- Type / points: `Major` / `2`
- Justification: Playing live across separate devices is essential to the multiplayer scope.
- Implementation: Implemented with synchronized online matches, latency-tolerant rendering, and reconnect/disconnect handling.
- Team member(s): `aapadill`, `wweerasi`

### Tournament system
- Type / points: `Minor` / `1`
- Justification: Tournaments add structured competition beyond one-off matches.
- Implementation: Implemented with tournament creation, registration, bracket rendering, match assignment, and progression rules.
- Team member(s): `aapadill`

### Game customization
- Type / points: `Minor` / `1`
- Justification: Customization improves UX and gives players control over how the game looks and feels.
- Implementation: Implemented with persisted game settings, customization UI, and application of settings in gameplay/rendering.
- Team member(s): `aapadill`, `wweerasi`

### Additional browser support
- Type / points: `Minor` / `1`
- Justification: Browser compatibility is necessary to keep the project usable and evaluable beyond a single development environment.
- Implementation: Tested and adjusted the UI/game flows across multiple browsers, fixing compatibility issues to keep behavior and presentation consistent.
- Team member(s): `gorg`, `mbutuzov` , `mshabano`

## Individual Contributions

### `wweerasi`
- **Features / modules / components:** Gameplay and frontend game UI; online match UX; customization integration.
- **Challenge:** Making sure the fast-paced gameplay felt smooth during online matches, especially when waiting for the server to confirm every single movement on top of dealing with internet lag and making the game playable on mobile touchscreens. Fixed by improving the frontend game engine so it could smoothly estimate where the ball and paddles should be between server updates, hiding the network delay from the players. Rebuilt the game interface to automatically adjust to different screen sizes and added dedicated touch controls, ensuring a fluid and responsive experience whether playing on a computer or a smartphone.

### `gorg`
- **Features / modules / components:** Worked mainly on infrastructure and integration. Set up the containerized application with Docker Compose.Contributed to HTTPS and reverse proxy configuration, backend structure decisions and app building, and cross-stack testing, debugging, and stabilization.
- **Challenge:** A key challenge was learning new frameworks and tools while building reliable connections between services before every part of the project was fully finalized. This required constant adjustment to keep the stack stable as features were added and integrated.

### `mbutuzov`
- **Features / modules / components:** Scrum/coordination; Frontend user management, and general frontend support.
- **Challenge:** In coordination line the biggest challenge is to manage five people, task break down and allocation. We tried to achieve that by using github issues and projects in combination with slack for general communication. From the frontend - the most interesting part was session management, as it required thinking through the frontend client side data persistence and its implications.

### `mshabano`
- **Features / modules / components:** Frontend architecture direction; major frontend implementation; feature integration.
- **Challenge:** Designed a scalable frontend architecture. Made UI/UX decisions focused on usability and responsiveness, keeping the interface clean and visually consistent. Built the frontend for /index, /friends, and /chat. Main challenge was integrating backend APIs and keeping error handling consistent across pages.

### `aapadill`
- **Features / modules / components:** Full database design from scratch (ERD, data dictionary, all phase schemas, avatar storage, stats strategy); backend migrations across all project phases; API standards; server-side WebSocket game loop; tournament flow and progression logic; derived stats schema.
- **Challenge:** Designing the full database upfront while anticipating every feature's needs and keeping the schema normalized — then adapting it on the fly (stats split, tournament states) without full redesigns. Learning Django migrations and Django Channels/WebSockets from scratch mid-project added to that pressure.

## Resources
Classic references:
- Django documentation — https://docs.djangoproject.com/
- Django REST Framework documentation — https://www.django-rest-framework.org/
- Django Channels documentation — https://channels.readthedocs.io/
- Nuxt documentation — https://nuxt.com/docs
- Vue documentation — https://vuejs.org/
- PostgreSQL documentation — https://www.postgresql.org/docs/
- nginx documentation — https://nginx.org/en/docs/
- MDN Web Docs — https://developer.mozilla.org/

AI usage:
- OpenAI latest general model and Codex-style coding model: used for code review support, bug triage, refactor suggestions, and some implementation acceleration.
- Claude Opus / Sonnet and Gemini Pro: used to cross-check implementation ideas, review logic, and compare solution approaches.
- Perplexity: used for early-stage research and quick topic lookup.
- Final decisions, code integration, testing, and project direction remained with the team.
- Documentation drafting and technical writing assistance.

Project-specific references:
- `docs/plan.md`
- Auth API: `docs/api/auth.md`
- Game API: `docs/api/game.md`
- Stats API: `docs/api/stats.md`
- DB: data dictionary `docs/db/data_dictionary.md`
- DB: index plan `docs/db/index_plan.md`
- DB: avatar storage strategy `docs/db/avatar_storage.md`
- DB: game schema mapping `docs/db/game_schema.md`
- DB: tournament schema mapping `docs/db/tournament_schema.md`
- Game docs: state schema `docs/game/game_state_schema.md`
