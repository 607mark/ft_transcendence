Team Roles:

Product Owner: Misha?

Project Manager / Scrum Master: Grego

Technical Lead / Archietect: All?

Developers: Grego, Kavini, Misha

HR Manager: Kavini

Preliminary chosen modules (subject to change)

WEB (7 pts)

	Major – Use a framework for frontend AND backend (2 pts)

	Frontend: Svelte SPA (TypeScript)

	Backend: Django (ASGI)

	Major – Real-time features (WebSockets) (2 pts)

	Django Channels

	Used for game sync (and later chat)

	Major – Allow users to interact with other users (2 pts)

	Minimal user profiles

	Friends list

	Minimal 1:1 chat (DM only)

	Minor – Use an ORM (1 pt)

	Django ORM + migrations


GAMING & USER EXPERIENCE (7 pts)

	Major – Implement a complete web-based game (2 pts)

	Pong (simple, real-time)

	Major – Remote players (2 pts)

	Two different browsers/machines

	Minor – Tournament system (1 pt)

	Simple bracket + registration

	Minor – Game statistics & match history (1 pt)

	Wins / losses

	Match list per user

	Minor – Spectator mode OR Game customization (1 pt)

	Pick one:

	Spectator watches live match

	OR simple customization (speed/theme)


----------------------------

FE: 
- Svelte
- WebSockets -> Maybe upgrade WebRTC
- Static assets

BE:
- Django

----------------------------

Optional changes, if someone wants to dive into anything specific but still important to resolve ASAP
- Cybersec module
- WebRTC
- 2FA
- Additional browsers
- Additional chat features
- Addtional Game features
- Backend as microservices

----------------------------

Sprint 0:

- Infra:

Objective: Make everything run together.

Tasks

	Create docker-compose.yml

	Configure nginx:

	HTTPS (self-signed)

	/ → frontend

	/api/ → backend

	/ws/ → backend (future)

	Add .env.example + .gitignore

	Add basic security headers in nginx

	Create docs/decisions.md

	Create README skeleton

- Backend:

Objective: Backend boots cleanly and answers one endpoint.

Tasks

	Initialize Django project

	Configure ASGI (Channels installed, unused is fine)

	Connect PostgreSQL

	Create /api/health endpoint

	Make backend run inside Docker

- Frontend:

Objective: Static frontend loads and talks to backend.

Tasks

	Create Svelte SPA (Vite)

	One page only

	Fetch /api/health

	Display result on page

	Frontend Dockerfile or dev server wired to nginx

Sprint 0 in retrospect

- Going through the subject. Deciding parameters roles, discussing ideas how to approach.
 / - Rotating roles until fits are found.
 / - How to use AI, trust but verify.
 / - Main communication channel: Slack
 / - Trying to keep weekly meetings and checkups, how progress has gone and checking where to next.
 / - Git Projects for tracking progress and errors and so on.
 / - Fork or branch, probably branch, branch rulesets, CI/CD (e.g. docker compose up), Pull requests. 
 / - 


----------------------------

Sprint 1:
- TBD