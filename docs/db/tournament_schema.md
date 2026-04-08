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
- `id`: integer, PK
- `name`: varchar, NOT NULL
- `status`: varchar, NOT NULL (open/in_progress/finished)
- `created_at`: timestamp, NOT NULL
- `started_at`: timestamp, NULL
- `ended_at`: timestamp, NULL

### `tournament_entries`
- `id`: integer, PK
- `tournament_id`: integer, FK -> `tournaments.id`, NOT NULL
- `user_id`: integer, FK -> `users.id`, NOT NULL
- `seed`: integer, NULL (used as bracket slot)
- `status`: varchar, NOT NULL (queued/assigned/eliminated/won)
- `match_id`: bigint, FK -> `matches.id`, NULL
- `created_at`: timestamp, NOT NULL

### `matches` (Bracket)
- `id`: bigint, PK
- `tournament_id`: bigint, NOT NULL for tournament matches
- `tournament_round`: integer, NOT NULL for tournament matches
- `status`: varchar(16), NOT NULL (scheduled/active/finished/canceled)
- `winner_participant_id`: bigint, FK -> `match_participants.id`, NULL

## Notes
- Bracket pairing is derived from `seed` (join order or ranking). Example: 1v8, 2v7, 3v6, 4v5.
- Tournament matches are just normal `matches` with `tournament_id` set.
- In the current Django schema, `matches.tournament_id` is a nullable numeric field, not a real foreign key yet.
