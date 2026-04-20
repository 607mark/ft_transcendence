# Tournament API

Base path: `/api/v1/tournaments`

## Overview

This API covers:
- tournament listing
- admin creation
- user registration
- admin start / bracket generation
- tournament match room creation
- bracket detail for frontend rendering

Tournament matches are stored in the existing `matches` table:
- `matches.tournament_id`
- `matches.tournament_round`

Only admins (`is_staff`) can:
- create tournaments
- start tournaments

Users can:
- list tournaments
- view tournament detail
- register / unregister while tournament status is `open`

## Endpoints

### `GET /api/v1/tournaments`

Returns the tournament list.

Response example:

```json
[
  {
    "id": 1,
    "name": "Weekend Cup",
    "status": "open",
    "min_players": 4,
    "max_players": 8,
    "start_mode": "manual",
    "seed_mode": "join_order",
    "winner_entry_id": null,
    "registered_count": 3,
    "can_register": true,
    "can_start": false,
    "is_registered": false,
    "created_at": "2026-04-16T15:00:00Z",
    "started_at": null,
    "ended_at": null
  }
]
```

### `POST /api/v1/tournaments`

Admin-only.

Request body:

```json
{
  "name": "Weekend Cup",
  "min_players": 4,
  "max_players": 8,
  "start_mode": "manual",
  "seed_mode": "join_order"
}
```

Rules:
- allowed player counts: `4`, `8`, `16`, `32`, `64`
- `min_players <= max_players`
- `start_mode`: `manual` or `auto`
- `seed_mode`: `join_order` or `random`

### `GET /api/v1/tournaments/<id>`

Returns tournament detail, entries, and generated bracket.

Response example:

```json
{
  "id": 1,
  "name": "Weekend Cup",
  "status": "in_progress",
  "min_players": 4,
  "max_players": 4,
  "start_mode": "manual",
  "seed_mode": "join_order",
  "winner_entry_id": null,
  "registered_count": 4,
  "can_register": false,
  "can_start": false,
  "is_registered": true,
  "entries": [
    {
      "id": 10,
      "user": { "id": 2, "username": "alice" },
      "seed": 1,
      "status": "assigned",
      "match_id": 41,
      "created_at": "2026-04-16T15:05:00Z"
    }
  ],
  "bracket": [
    {
      "round": 1,
      "matches": [
        {
          "id": 41,
          "round": 1,
          "status": "scheduled",
          "winner_participant_id": null,
          "participants": [
            { "participant_id": 101, "user_id": 2, "username": "alice", "team": 1, "score": 0, "result": null },
            { "participant_id": 102, "user_id": 3, "username": "bob", "team": 2, "score": 0, "result": null }
          ]
        }
      ]
    }
  ]
}
```

### `POST /api/v1/tournaments/<id>/register`

Authenticated user registration.

Rules:
- tournament must exist
- tournament status must be `open`
- user cannot already be registered
- registered count cannot exceed `max_players`

If `start_mode = auto` and the tournament reaches `max_players`, bracket generation runs immediately.

### `DELETE /api/v1/tournaments/<id>/register`

Authenticated user unregistration.

Rules:
- registration must exist
- tournament must still be `open`

### `POST /api/v1/tournaments/<id>/start`

Admin-only.

Rules:
- tournament must exist
- tournament status must be `open`
- registered count must be one of `4`, `8`, `16`, `32`, `64`
- registered count must be between `min_players` and `max_players`

Bracket generation behavior:
- assigns seeds
- creates all round placeholders in `matches`
- creates round 1 `match_participants`
- assigns each entry to its round 1 match
- changes tournament status to `in_progress`

Bracket payload notes:
- `winner_participant_id` refers to `participants[].participant_id`
- `participants` are returned in stable `team` order
- when a tournament match finishes:
  - the losing entry becomes `eliminated`
  - the winning entry is assigned to the next-round placeholder match
  - when the final match finishes, the tournament becomes `finished` and `winner_entry_id` is set

### `POST /api/v1/tournaments/matches/<match_id>/room`

Authenticated, assigned-player only.

Creates or reuses an online room for a specific tournament match.

Rules:
- match must exist
- match must belong to a tournament
- match must not already be finished or canceled
- match must already have exactly two assigned participants
- only those two assigned users can create or reuse the room
- the room is bound to the existing `matches` row and does not create a new match record

Response example:

```json
{
  "room_code": "AB12",
  "status": "open",
  "expires_in_seconds": 600,
  "match_id": 41
}
```

Behavior notes:
- repeated calls for the same `match_id` reuse the same open/active room
- only the assigned tournament players can join the room over WebSocket
- when the game ends, the existing tournament match is finalized and normal tournament progression runs
- tournament match rooms always use default game settings for fairness; player customization does not apply

## Seeding

`seed_mode = join_order`
- first registered user gets seed `1`
- second gets seed `2`
- etc.

`seed_mode = random`
- registered users are shuffled at start
- shuffled order becomes seed order

## Bracket generation

Current bracket generation is single-elimination without byes.

That means:
- only power-of-two participant counts can start
- pairings are generated as `1 vs N`, `2 vs N-1`, etc.
- later rounds are created as placeholder `matches`

## Status transitions

Tournament statuses:
- `open`
- `in_progress`
- `finished`

Tournament entry statuses:
- `queued`
- `assigned`
- `eliminated`
- `won`

Supported entry transitions:
- `queued -> assigned`
- `assigned -> eliminated`
- `assigned -> won`
