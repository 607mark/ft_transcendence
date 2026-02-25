# Game Schema

This document defines the game-related tables and how they map to the current schema.

## Logical Tables (Required by Task)
- Games
- GameSessions
- MatchResults
- PlayerStats

## Implementation Mapping (Current Schema)
- Games: implicit (single game type: Pong). We do not store a separate `games` table.
- GameSessions: `matches`
- MatchResults: `match_participants` (plus `matches.winner_participant_id`)
- PlayerStats: `user_stats`

## Tables in Use

### `matches` (GameSessions)
- `id`: integer, PK
- `status`: varchar (scheduled/active/finished/canceled)
- `tournament_id`: integer, FK -> `tournaments.id`, NULL for casual
- `tournament_round`: integer, NULL for casual
- `started_at`: timestamp, NULL
- `ended_at`: timestamp, NULL
- `settings_id`: integer, FK -> `game_settings.id`, NULL
- `winner_participant_id`: integer, FK -> `match_participants.id`, NULL

### `match_participants` (MatchResults)
- `id`: integer, PK
- `match_id`: integer, FK -> `matches.id`, NOT NULL
- `user_id`: integer, FK -> `users.id`, NOT NULL
- `team`: integer, NULL (1/2 for 1v1)
- `score`: integer, NOT NULL, default 0
- `result`: varchar, NULL (win/loss/draw)

### `user_stats` (PlayerStats)
- `id`: integer, PK
- `user_id`: integer, FK -> `users.id`, NOT NULL, UNIQUE
- `wins`: integer, NOT NULL, default 0
- `losses`: integer, NOT NULL, default 0
- `rank`: integer, NULL
- `level`: integer, NULL
- `last_match_at`: timestamp, NULL

## Notes
- If you later support multiple game types, add a `games` table and reference it from `matches`.
- For tournaments, `matches.tournament_id` and `matches.tournament_round` tie sessions to a bracket.
