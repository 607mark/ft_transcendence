# ft_transcendence - Execution Plan

## Big Picture

```
Week 1: Planning & Setup           -> Everything documented, dev env running
Week 2: Platform + Local Game      -> Users can login, local 2-player Pong works
Week 3: Online Multiplayer + Stats -> Two browsers play Pong online, match results saved
Week 4: Features + Polish          -> Tournaments, customization, compliance, docs
```

***

## Week 1: Foundation (Planning + Infrastructure)

Goal: Everyone knows what to build, dev environment works, game rules defined

### DB Team (8 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W1-DB-01 | Complete ERD for all entities | ERD diagram (users, games, tournaments, stats) | - |
| W1-DB-02 | Data dictionary | Tables with PK/FK, types, constraints | W1-DB-01 |
| W1-DB-03 | Phase 1 schema (auth/social) | List: Users, Profiles, Friends, ChatMessages | W1-DB-02 |
| W1-DB-04 | Avatar storage strategy | Document: file storage approach | - |
| W1-DB-05 | Game schema | Tables: Games, GameSessions, MatchResults, PlayerStats | W1-DB-02 |
| W1-DB-06 | Tournament schema | Tables: Tournaments, TournamentEntries, Brackets | W1-DB-02 |
| W1-DB-07 | Stats aggregation strategy | Decision: stored vs computed stats | W1-DB-05 |
| W1-DB-08 | Index plan (draft) | Performance indexes for common queries | W1-DB-02 |

### Backend Team (4 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W1-BE-01 | Django project setup | Booting Django app with .env config | - |
| W1-BE-02 | Database connection | Postgres connected, migrations work | W1-BE-01, W1-DB-03 |
| W1-BE-03 | Health endpoint | `GET /api/health` returns JSON | W1-BE-01 |
| W1-BE-04 | API standards | Document: `/api/v1` structure, error format | - |

### Frontend Team (4 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W1-FE-01 | Svelte project setup | Running Svelte app with .env | - |
| W1-FE-02 | Base layout | Nav bar + footer shell | W1-FE-01 |
| W1-FE-03 | Health check integration | UI shows backend status | W1-BE-03 |
| W1-FE-04 | Temp styling | Basic CSS (can change later) | W1-FE-01 |

### Game Team (5 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W1-GAME-01 | Game rules document | Scoring (first to 11?), paddle speed, ball physics | - |
| W1-GAME-02 | WebSocket events spec | List all events: `input`, `game_state`, `score`, etc. | - |
| W1-GAME-03 | State schema | JSON structure for game state | W1-GAME-01 |
| W1-GAME-04 | Authority model decision | Document: Server-authoritative (recommended) | - |
| W1-GAME-05 | Start local prototype | Basic canvas + ball + paddles rendering | W1-GAME-01 |

Week 1 Deliverable: Dev environment runs, all teams know what to build, local game visible on screen

***

## Week 2: Platform + Local Game Prototype

Goal: Users can signup/login/chat, fully playable local 2-player Pong

### DB Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W2-DB-01 | Apply Phase 1 migrations | Users, Profiles, Friends, Chat tables exist | W1-DB-03 |
| W2-DB-02 | Verify relationships | Test queries work, FKs enforced | W2-DB-01 |

### Backend Team (5 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W2-BE-01 | Auth endpoints | `POST /api/v1/auth/signup`, `/login`, `/logout` | W2-DB-01 |
| W2-BE-02 | Profile CRUD + avatar | `GET/PUT /api/v1/profile`, file upload | W2-DB-01 |
| W2-BE-03 | Friends system | `POST /api/v1/friends`, online status | W2-DB-01 |
| W2-BE-04 | Chat API | `GET/POST /api/v1/messages` | W2-DB-01 |
| W2-BE-05 | Public API scaffold | API key model, rate limit middleware | - |

### Frontend Team (4 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W2-FE-01 | Auth UI | Login/signup forms | W2-BE-01 |
| W2-FE-02 | Profile page | Edit profile, upload avatar | W2-BE-02 |
| W2-FE-03 | Friends UI | Friend list, add/remove buttons | W2-BE-03 |
| W2-FE-04 | Chat interface | 1:1 chat window | W2-BE-04 |

### Game Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W2-GAME-01 | Complete local 1v1 Pong | Two players on same keyboard can play full game with scoring | W1-GAME-05 |
| W2-GAME-02 | Input packet spec | JSON format: `{type: "input", action: "paddle_up"}` | W1-GAME-02 |

W2-GAME-01 Details:
```typescript
// What must work by end of Week 2:
- Canvas rendering (800x600)
- Ball physics (movement, acceleration, wall bounce)
- Two paddles (W/S keys for P1, Arrow keys for P2)
- Collision detection (ball-paddle, ball-walls)
- Scoring system (first to 11 wins)
- Game loop at 60fps
- Win condition + reset

// File structure:
frontend/src/game/
   GameEngine.ts      // PURE logic (no DOM)
   LocalGame.ts       // Wrapper for local play
   entities/
      Ball.ts
      Paddle.ts
   physics.ts         // Collision detection
```

Week 2 Deliverable: Users can create accounts and play local Pong (2 players, 1 keyboard)

***

## Week 3: Online Multiplayer

Goal: Two players on different computers can play Pong online and results are saved

### DB Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W3-DB-01 | Apply game schema migrations | Games, GameSessions, MatchResults tables | W1-DB-05 |
| W3-DB-02 | Test game queries | Verify insert/query match results | W3-DB-01 |

### Backend Team (3 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W3-BE-01 | Port game logic to Django | Copy `GameEngine` from frontend -> Python | W2-GAME-01 |
| W3-BE-02 | WebSocket game loop | Django Channels consumer, 60 tick/sec loop | W3-BE-01, W1-GAME-02 |
| W3-BE-03 | Match persistence | Save results to DB after game ends | W3-DB-01, W3-BE-02 |

W3-BE-01 Note: Translate TypeScript -> Python
```python
# backend/game/engine.py
class GameEngine:
    def __init__(self):
        self.ball = Ball(x=400, y=300)
        self.paddle1 = Paddle(x=20, y=260)
        self.paddle2 = Paddle(x=770, y=260)
        
    def update(self, delta_time: float, inputs: dict):
        # SAME LOGIC as Week 2 TypeScript version
        self.update_ball(delta_time)
        self.check_collisions()
        # ...
    
    def get_state(self) -> dict:
        return {'ball': {...}, 'paddles': {...}}
```

### Frontend Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W3-FE-01 | Online game component | New `OnlineGame.ts` that uses WebSocket | W3-BE-02 |
| W3-FE-02 | Lobby UI | Join game, waiting room | W3-BE-02 |

W3-FE-01 Note: Keep rendering, change input source
```typescript
// frontend/src/game/OnlineGame.ts
export class OnlineGame {
    socket: WebSocket;
    
    constructor(roomId: string) {
        this.socket = new WebSocket(`ws://server/game/${roomId}`);
        
        // Send inputs to server
        window.addEventListener('keydown', (e) => {
            this.socket.send(JSON.stringify({
                type: 'input',
                action: e.key === 'ArrowUp' ? 'paddle_up' : 'paddle_down'
            }));
        });
        
        // Receive state from server
        this.socket.onmessage = (event) => {
            const state = JSON.parse(event.data);
            this.render(state);  // SAME render() as Week 2!
        };
    }
}
```

### Game Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W3-GAME-01 | Interpolation spec | Document: smooth rendering between ticks | W2-GAME-01 |
| W3-GAME-02 | Reconnection spec | Handle disconnect/reconnect flow | W1-GAME-02 |

Week 3 Deliverable: Two browsers on different computers play Pong together online

***

## Week 4: Features + Polish

Goal: Tournaments, customization, stats all functional

### DB Team (1 task)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-DB-01 | Apply tournament migrations | Tournament tables + constraints | W1-DB-06 |

### Backend Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-BE-01 | Tournament API | Create tournament, bracket generation | W4-DB-01 |
| W4-BE-02 | Customization API | Save/load game settings | W3-BE-02 |

### Frontend Team (3 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-FE-01 | Tournament UI | Bracket display, registration | W4-BE-01 |
| W4-FE-02 | Customization UI | Settings panel (ball speed, colors) | W4-BE-02 |
| W4-FE-03 | Stats page | Match history, leaderboard | W3-BE-03 |

### Game Team (2 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-GAME-01 | Tournament flow logic | Match progression rules | W4-BE-01 |
| W4-GAME-02 | Customization effects | How settings change gameplay | W4-BE-02 |

### Backend Team (additional Week 4 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-BE-03 | Security audit | Input validation, auth checks, HTTPS | All BE tasks |
| W4-BE-04 | API documentation | Public API docs with examples | W2-BE-05 |

### Frontend Team (additional Week 4 tasks)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-FE-04 | Privacy Policy + Terms | Real content pages in footer | - |
| W4-FE-05 | UI polish | Remove console errors, smooth animations | All FE tasks |

### Game Team (additional Week 4 task)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-GAME-03 | Edge case handling | Reconnection, lag, timeouts | W3-GAME-02 |

### DB Team (additional Week 4 task)
| Ticket | What | Output | Depends On |
|--------|------|--------|------------|
| W4-DB-02 | Apply indexes | Performance optimization | W1-DB-08 |

Week 4 Deliverable: Tournaments work, players can customize games, stats tracked, and compliance tasks are done

***

## Important Dependencies

```
Week 1 -> Week 2
  - W1-GAME-05 must start so W2-GAME-01 can finish
  - W1-DB-03 must finish so W2-DB-01 can run migrations

Week 2 -> Week 3 (MOST IMPORTANT)
  - W2-GAME-01 MUST be 100% done - this is your game logic!
  - Backend team copies GameEngine from W2-GAME-01 to Python
  - Frontend team swaps LocalGame -> OnlineGame

Week 3 -> Week 4
  - W3-BE-03 (match persistence) needed for W4-FE-03 (stats)
  - W3-BE-02 (WebSocket) needed for W4-BE-02 (customization)

Week 4 -> Evaluation
  - W4-FE-04 (Privacy/Terms) is mandatory for passing
  - W4-BE-03 (Security audit) prevents automatic failure
```

***

## Progress Tracking Template

Use this in each GitHub issue description:

```markdown
## Task
- What this issue delivers and why it matters.

## Acceptance Criteria
- [ ] Criterion 1
- [ ] Criterion 2

## Dependencies
- Depends on: W?-?? or None
- Blocks: W?-?? or None
```

***

## Success Metrics (End of Each Week)

| Week | Must Demo This |
|------|---------------|
| Week 1 | Health endpoint works, ERD on screen, ball bouncing |
| Week 2 | Login works, local Pong is playable (full game) |
| Week 3 | Two laptops play Pong together online |
| Week 4 | Tournament bracket displays, customization changes game, Privacy Policy exists |
