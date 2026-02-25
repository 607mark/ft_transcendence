# Index Plan (Draft)

This is a draft list of performance indexes for common queries. Adjust after usage data.

## users
- UNIQUE(`username`)
- UNIQUE(`email`)

## profiles
- UNIQUE(`user_id`)

## friendships
- UNIQUE(`sender_id`, `receiver_id`)
- INDEX(`sender_id`)
- INDEX(`receiver_id`)

## chat_threads
- INDEX(`created_at`)

## chat_participants
- INDEX(`thread_id`)
- INDEX(`user_id`)
- UNIQUE(`thread_id`, `user_id`) (prevents duplicate participation)

## chat_messages
- INDEX(`thread_id`, `created_at`)
- INDEX(`sender_id`)

## game_settings
- INDEX(`owner_user_id`)

## matches
- INDEX(`tournament_id`)
- INDEX(`tournament_id`, `tournament_round`)
- INDEX(`status`)
- INDEX(`started_at`)

## match_participants
- INDEX(`match_id`)
- INDEX(`user_id`)
- UNIQUE(`match_id`, `user_id`) (prevents duplicate participant rows)

## user_stats
- UNIQUE(`user_id`)

## achievements
- UNIQUE(`code`)

## user_achievements
- INDEX(`user_id`)
- INDEX(`achievement_id`)
- UNIQUE(`user_id`, `achievement_id`)

## tournaments
- INDEX(`status`)
- INDEX(`created_at`)

## tournament_entries
- INDEX(`tournament_id`)
- INDEX(`tournament_id`, `status`)
- INDEX(`tournament_id`, `seed`)
- INDEX(`user_id`)

## api_keys
- UNIQUE(`key_hash`)

## api_key_usage
- INDEX(`api_key_id`)
- INDEX(`used_at`)

## oauth_accounts
- INDEX(`user_id`)
- UNIQUE(`provider`, `provider_user_id`)

## user_2fa
- UNIQUE(`user_id`)
