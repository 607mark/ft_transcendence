# Tournament Schema

This document defines the tournament-related tables and how they map to the current schema.

## Logical Tables (Required by Task)
- Tournaments
- TournamentEntries
- Brackets

## Implementation Mapping (Current Schema)
- Tournaments: `tournaments`
- TournamentEntries: `tournament_entries`
- Brackets: stored in `matches` using `tournament_id` + `tournament_round`

## Tables in Use

### `tournaments`
- `id`: bigint, PK
- `name`: varchar(128), NOT NULL
- `status`: varchar(16), NOT NULL (open/in_progress/finished)
- `min_players`: integer, NOT NULL, allowed values (4/8/16/32/64)
- `max_players`: integer, NOT NULL, allowed values (4/8/16/32/64)
- `start_mode`: varchar(16), NOT NULL (manual/auto)
- `seed_mode`: varchar(16), NOT NULL (join_order/random)
- `winner_entry_id`: bigint, FK -> `tournament_entries.id`, NULL
- `created_at`: timestamp with time zone, NOT NULL
- `started_at`: timestamp with time zone, NULL
- `ended_at`: timestamp with time zone, NULL
- CHECK `min_players <= max_players`

### `tournament_entries`
- `id`: bigint, PK
- `tournament_id`: bigint, FK -> `tournaments.id`, NOT NULL
- `user_id`: bigint, FK -> `users.id`, NOT NULL
- `seed`: integer, NULL (used as bracket slot)
- `status`: varchar(16), NOT NULL (queued/assigned/eliminated/won)
- `match_id`: bigint, FK -> `matches.id`, NULL
- `created_at`: timestamp with time zone, NOT NULL
- UNIQUE(`tournament_id`, `user_id`)
- UNIQUE(`tournament_id`, `seed`) when `seed IS NOT NULL`

### `matches` (Bracket)
- `id`: bigint, PK
- `tournament_id`: bigint, FK -> `tournaments.id`, NULL for casual matches
- `tournament_round`: integer, NULL for casual matches
- `status`: varchar(16), NOT NULL (scheduled/active/finished/canceled)
- `winner_participant_id`: bigint, FK -> `match_participants.id`, NULL
- CHECK `tournament_id` and `tournament_round` are both NULL or both NOT NULL

## Notes
- Tournament bracket sizes are currently restricted to 4, 8, 16, 32, or 64 players. This avoids byes and keeps bracket generation simple.
- `start_mode = manual` means an admin starts the tournament once registration meets the minimum.
- `start_mode = auto` means the tournament should start automatically once registration reaches `max_players`.
- `seed_mode` controls first-round pairing order:
  - `join_order`: first registered gets seed 1, second gets seed 2, etc.
  - `random`: seeds are shuffled when the tournament starts.
- `winner_entry_id` is an explicit pointer to the tournament winner for easier tournament summary queries.
- `winner_entry_id` must point to an entry that belongs to the same tournament.
- Bracket pairing is derived from `seed` (join order or ranking). Example: 1v8, 2v7, 3v6, 4v5.
- Tournament matches are just normal `matches` with `tournament_id` set.
- Entry status transitions are intentionally strict:
  - `queued -> assigned`
  - `assigned -> eliminated`
  - `assigned -> won`
  - terminal states: `eliminated`, `won`
