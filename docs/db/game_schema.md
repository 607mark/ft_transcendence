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
- `id`: bigint, PK
- `status`: varchar(16), NOT NULL (scheduled/active/finished/canceled)
- `tournament_id`: bigint, FK -> `tournaments.id`, NULL for casual
- `tournament_round`: integer, NULL for casual
- `started_at`: timestamp with time zone, NULL
- `ended_at`: timestamp with time zone, NULL
- `settings_id`: bigint, FK -> `game_settings.id`, NULL
- `winner_participant_id`: bigint, FK -> `match_participants.id`, NULL
- CHECK `tournament_id` and `tournament_round` are both NULL or both NOT NULL

### `match_participants` (MatchResults)
- `id`: bigint, PK
- `match_id`: bigint, FK -> `matches.id`, NOT NULL
- `user_id`: bigint, FK -> `users.id`, NOT NULL
- `team`: smallint, NULL (1/2 for 1v1)
- `score`: integer, NOT NULL, default 0
- `result`: varchar(8), NULL (win/loss/draw)
- UNIQUE(`match_id`, `user_id`)

### `user_stats` (PlayerStats)
- `id`: bigint, PK
- `user_id`: bigint, FK -> `users.id`, NOT NULL, UNIQUE
- `wins`: integer, NOT NULL, default 0 (total: online + tournament)
- `losses`: integer, NOT NULL, default 0 (total: online + tournament)
- `online_wins`: integer, NOT NULL, default 0
- `online_losses`: integer, NOT NULL, default 0
- `tournament_wins`: integer, NOT NULL, default 0
- `tournament_losses`: integer, NOT NULL, default 0
- `rank`: integer, NULL
- `level`: integer, NULL
- `last_match_at`: timestamp with time zone, NULL
- `online_last_match_at`: timestamp with time zone, NULL
- `tournament_last_match_at`: timestamp with time zone, NULL

## Notes
- If you later support multiple game types, add a `games` table and reference it from `matches`.
- For tournaments, `matches.tournament_id` and `matches.tournament_round` tie sessions to a bracket.
