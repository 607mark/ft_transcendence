# Data Dictionary

This dictionary lists each table with columns, types, and constraints. PK = primary key, FK = foreign key.

## `users`
> Physical table. Extends Django `AbstractUser`.
> System fields are present in the DB but not used by application logic.

**App fields**
- `id`: bigint, PK
- `username`: varchar(150), NOT NULL, UNIQUE
- `email`: varchar(254), NOT NULL, UNIQUE
- `is_active`: boolean, NOT NULL, default true
- `date_joined`: timestamp, NOT NULL

**System fields** _(Django-managed, do not use in app logic)_
- `password`: varchar(128), NOT NULL
  — Hashed by Django. Use `set_password()` / `check_password()` in app logic.
  Never assign directly.
- `last_login`: timestamp, NULL
- `first_name`: varchar(150)
- `last_name`: varchar(150)
- `is_staff`: boolean, NOT NULL, default false
- `is_superuser`: boolean, NOT NULL, default false

## `profiles`
- `id`: bigint, PK
- `user_id`: bigint, FK -> `users.id`, NOT NULL, UNIQUE
- `display_name`: varchar(64), NULL
- `bio`: text, NULL
- `avatar_url`: varchar(255), NULL (path to uploaded avatar file)
- `last_seen_at`: timestamp, NULL
- `created_at`: timestamp, NOT NULL
- `updated_at`: timestamp, NOT NULL

## `friendships`
- `id`: bigint, PK
- `sender_id`: bigint, FK -> `users.id`, NOT NULL
- `receiver_id`: bigint, FK -> `users.id`, NOT NULL
- `status`: varchar(16), NOT NULL (pending/accepted/rejected)
- `created_at`: timestamp, NOT NULL
- `updated_at`: timestamp, NOT NULL
- UNIQUE(`sender_id`, `receiver_id`)

## `chat_threads`
- `id`: bigint, PK
- `type`: varchar(16), NOT NULL (direct/group)
- `created_at`: timestamp, NOT NULL

## `chat_participants`
- `id`: bigint, PK
- `thread_id`: bigint, FK -> `chat_threads.id`, NOT NULL
- `user_id`: bigint, FK -> `users.id`, NOT NULL

## `chat_messages`
- `id`: bigint, PK
- `thread_id`: bigint, FK -> `chat_threads.id`, NOT NULL
- `sender_id`: bigint, FK -> `users.id`, NOT NULL
- `content`: text, NOT NULL
- `created_at`: timestamp, NOT NULL

## `game_settings`
- `id`: bigint, PK
- `owner_user_id`: bigint, FK -> `users.id`, NULL
- `settings_json`: jsonb, NOT NULL
- `created_at`: timestamp with time zone, NOT NULL

## `matches`
- `id`: bigint, PK
- `status`: varchar(16), NOT NULL (scheduled/active/finished/canceled)
- `tournament_id`: bigint, FK -> `tournaments.id`, NULL
- `tournament_round`: integer, NULL
- `started_at`: timestamp with time zone, NULL
- `ended_at`: timestamp with time zone, NULL
- `settings_id`: bigint, FK -> `game_settings.id`, NULL
- `winner_participant_id`: bigint, FK -> `match_participants.id`, NULL
- CHECK (`tournament_id` and `tournament_round` are both NULL or both NOT NULL)

## `match_participants`
- `id`: bigint, PK
- `match_id`: bigint, FK -> `matches.id`, NOT NULL
- `user_id`: bigint, FK -> `users.id`, NOT NULL
- `team`: smallint, NULL
- `score`: integer, NOT NULL, default 0
- `result`: varchar(8), NULL (win/loss/draw)
- UNIQUE(`match_id`, `user_id`)

## `user_stats`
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

## `achievements`
- `id`: integer, PK
- `code`: varchar, NOT NULL, UNIQUE
- `name`: varchar, NOT NULL
- `description`: text, NULL

## `user_achievements`
- `id`: integer, PK
- `user_id`: integer, FK -> `users.id`, NOT NULL
- `achievement_id`: integer, FK -> `achievements.id`, NOT NULL
- `progress`: integer, NOT NULL, default 0
- `unlocked`: boolean, NOT NULL, default false
- `unlocked_at`: timestamp, NULL

## `tournaments`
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

## `tournament_entries`
- `id`: bigint, PK
- `tournament_id`: bigint, FK -> `tournaments.id`, NOT NULL
- `user_id`: bigint, FK -> `users.id`, NOT NULL
- `seed`: integer, NULL
- `status`: varchar(16), NOT NULL (queued/assigned/eliminated/won)
- `match_id`: bigint, FK -> `matches.id`, NULL
- `created_at`: timestamp with time zone, NOT NULL
- UNIQUE(`tournament_id`, `user_id`)
- UNIQUE(`tournament_id`, `seed`) when `seed IS NOT NULL`

## Authentication / Security

## `api_keys`
- `id`: integer, PK
- `key_hash`: varchar, NOT NULL, UNIQUE
- `label`: varchar, NULL
- `created_at`: timestamp, NOT NULL
- `last_used_at`: timestamp, NULL

## `api_key_usage`
- `id`: integer, PK
- `api_key_id`: integer, FK -> `api_keys.id`, NOT NULL
- `endpoint`: varchar, NOT NULL
- `used_at`: timestamp, NOT NULL

## `oauth_accounts`
- `id`: integer, PK
- `user_id`: integer, FK -> `users.id`, NOT NULL
- `provider`: varchar, NOT NULL
- `provider_user_id`: varchar, NOT NULL
- `access_token`: varchar, NULL
- `refresh_token`: varchar, NULL
- `created_at`: timestamp, NOT NULL

## `user_2fa`
- `id`: integer, PK
- `user_id`: integer, FK -> `users.id`, NOT NULL, UNIQUE
- `secret`: varchar, NOT NULL
- `enabled`: boolean, NOT NULL, default false
- `backup_codes`: text, NULL
- `updated_at`: timestamp, NOT NULL

## `authtoken_token`
*(System table managed by Django REST Framework for token-based authentication)*
- `key`: varchar(40), PK
- `user_id`: bigint, FK -> `users.id`, NOT NULL, UNIQUE
- `created`: timestamp, NOT NULL
