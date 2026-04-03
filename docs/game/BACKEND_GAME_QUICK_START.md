# Backend Game Implementation: Quick Start Checklist

**Use this as your daily task list. Cross off as you complete each step.**

---

## Phase 1: Django Setup (Est. 30 min)

- [ ] **1.1** Fix app config: `backend/apps/game/apps.py` line 6 → change `'game'` to `'apps.game'`
- [ ] **1.2** Add `'apps.game'` to `INSTALLED_APPS` in `backend/core/settings.py`
- [ ] **1.3** Update `backend/core/asgi.py` with WebSocket routing (copy full code from BACKEND_GAME_DEV_PLAN.md Phase 1.3)
- [ ] **1.4** Create `backend/apps/game/routing.py` with consumer URL pattern
- [ ] **1.5** Boot test: `python manage.py shell` → `from apps.game.routing import websocket_urlpatterns`

---

## Phase 2: Database Models (Est. 45 min)

- [ ] **2.1** Replace `backend/apps/game/models.py` with Match, MatchParticipant, UserStats models (from PLAN doc Phase 2.1)
- [ ] **2.2** Replace `backend/apps/game/admin.py` with admin registration (from PLAN doc Phase 2.2)
- [ ] **2.3** Run migrations:
  ```bash
  python manage.py makemigrations game
  python manage.py migrate game
  ```
- [ ] **2.4** Verify: Visit `http://localhost:8000/admin` → GAME section exists

---

## Phase 3: Port Game Engine (Est. 2 hours)

Create new files under `backend/apps/game/engine/`:

- [ ] **3.1** Create `backend/apps/game/engine/__init__.py` (empty file)
- [ ] **3.2** Create `backend/apps/game/engine/ball.py` (copy from PLAN doc Phase 3.2)
- [ ] **3.3** Create `backend/apps/game/engine/paddle.py` (copy from PLAN doc Phase 3.3)
- [ ] **3.4** Create `backend/apps/game/engine/physics.py` (copy from PLAN doc Phase 3.4)
- [ ] **3.5** Create `backend/apps/game/engine/engine.py` (copy from PLAN doc Phase 3.5, big file!)
- [ ] **3.6** Create `backend/apps/game/tests/test_engine.py` (from PLAN doc Phase 3.6)
- [ ] **3.7** Test: `python manage.py test apps.game.tests.test_engine` → All pass ✓

---

## Phase 4: WebSocket Consumer (Est. 90 min)

- [ ] **4.1** Replace `backend/apps/game/consumers.py` with full GameConsumer code (from PLAN doc Phase 4.1, LARGE FILE)
- [ ] **4.2** Verify: `python manage.py runserver` → No import errors in console

**Test with frontend:**

- [ ] **4.3a** Open two browser tabs: `http://localhost:3000/game?room=test123`
- [ ] **4.3b** Check browser console for "Connected to game room"
- [ ] **4.3c** Check Django console for "Received connection" messages

---

## Phase 5: REST API (Est. 60 min)

- [ ] **5.1** Create `backend/apps/game/serializers.py` (from PLAN doc Phase 5.1)
- [ ] **5.2** Replace `backend/apps/game/views.py` with REST endpoints (from PLAN doc Phase 5.2)
- [ ] **5.3** Update `backend/core/urls.py` to register game routes (from PLAN doc Phase 5.3)
- [ ] **5.4** Test endpoints:
  ```bash
  curl -H "Authorization: Token YOUR_TOKEN" http://localhost:8000/api/v1/leaderboard
  ```

---

## Phase 6: Frontend Integration (Est. 1+ hour)

**Optional for MVP. Only do if you need online mode working in frontend.**

- [ ] **6.1** Create `frontend/game/OnlineGame.ts` (skeleton from PLAN doc Phase 6.1)
- [ ] **6.2** Modify `frontend/app/pages/game.vue` (route logic from PLAN doc Phase 6.2)
- [ ] **6.3** Test: Local game still works (`/game` without room param)
- [ ] **6.4** Test: Online game works (`/game?room=test123`)

---

## Verification Checklist

Before marking as complete:

### Backend
- [ ] Django boots without import errors
- [ ] Models exist in admin
- [ ] Engine tests pass
- [ ] WebSocket consumer accepts connections
- [ ] REST API returns data

### Integration
- [ ] Two browser tabs can connect to same room
- [ ] Both see same state over time
- [ ] Game progresses to finished state
- [ ] Results saved in database (check admin)
- [ ] Stats updated (check `user_stats` table)

---

## Database Check

After playing a full game, verify results were saved:

```bash
python manage.py dbshell
# In psql:
SELECT * FROM matches WHERE status = 'finished' ORDER BY ended_at DESC LIMIT 1;
SELECT * FROM match_participants WHERE match_id = <match_id>;
SELECT * FROM user_stats ORDER BY last_match_at DESC LIMIT 5;
```

---

## Common Issues During Implementation

| Problem | Solution |
|---------|----------|
| `ImportError: No module named 'apps.game'` | Check app name in settings.py INSTALLED_APPS |
| WebSocket connection fails | Check ASGI routing in core/asgi.py |
| Game doesn't update ball | Check engine.update() is called in consumer loop |
| Stats not saving | Wrap DB code in `database_sync_to_async()` |
| Nginx 404 on /ws/ | Check nginx config includes WebSocket location block |

---

## Git Workflow

Commit after each phase:

```bash
# Phase 1
git add backend/core/
git commit -m "feat(game): setup Django Channels ASGI routing"

# Phase 2
git add backend/apps/game/models.py backend/apps/game/admin.py backend/apps/game/migrations/
git commit -m "feat(game): add Match, MatchParticipant, UserStats models with migrations"

# Phase 3
git add backend/apps/game/engine/ backend/apps/game/tests/
git commit -m "feat(game): port GameEngine from TypeScript to Python"

# Phase 4
git add backend/apps/game/consumers.py backend/apps/game/routing.py
git commit -m "feat(game): implement WebSocket consumer with 60 Hz game loop"

# Phase 5
git add backend/apps/game/serializers.py backend/apps/game/views.py backend/core/urls.py
git commit -m "feat(game): add REST API endpoints for match history and leaderboard"

# Phase 6 (optional)
git add frontend/game/OnlineGame.ts frontend/app/pages/game.vue
git commit -m "feat(frontend): add OnlineGame client for multiplayer mode"
```

---

## Expected Time Investment

- Phase 1 (Setup): 30 min
- Phase 2 (Models): 45 min
- Phase 3 (Engine): 2 hours
- Phase 4 (Consumer): 90 min
- Phase 5 (API): 60 min
- Phase 6 (Frontend): 1+ hour (optional)

**Total: ~5-6 hours for MVP (Phases 1-5)**

---

## What Local Game Does (No Changes Needed)

Your existing frontend code at `frontend/app/pages/game.vue` and `frontend/game/LocalGame.ts` will continue to work:
- Two players on same computer can play
- No backend involved
- Full game works locally

**This stays unchanged until Week 3 when you add online mode.**

---

## When You're Blocked

1. **Check logs first:**
   ```bash
   docker logs django-docker  # Backend errors
   docker logs frontend       # Frontend errors
   docker logs nginx          # Proxy errors
   ```

2. **Test each layer independently:**
   - Engine: `python manage.py test apps.game.tests`
   - API: `curl -H "Authorization: Token X" http://localhost:8000/api/v1/leaderboard`
   - WebSocket: Browser console (look for connection/disconnection messages)

3. **Refer to BACKEND_GAME_DEV_PLAN.md** for code examples and detailed explanations

---

## Success Criteria

You'll know you're done when:

✅ Two players on different devices can play Pong online  
✅ Game state syncs perfectly (no divergence)  
✅ Scores update correctly  
✅ Match results persist in database  
✅ Leaderboard endpoint returns stats  
✅ No console errors or warnings  

