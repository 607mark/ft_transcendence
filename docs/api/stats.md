# Stats API

## Leaderboard

Endpoint:

```text
GET /api/v1/stats/leaderboard
```

Query parameters:
- `mode`: `all` | `online` | `tournament` (default: `all`)
- `limit`: `1..100` (default: `10`)

Mode rule:
- `online` = finished matches where `matches.tournament_id IS NULL`
- `tournament` = finished matches where `matches.tournament_id IS NOT NULL`
- `all` = both combined

Notes:
- leaderboard is backed by `user_stats`
- `wins`, `losses`, and `last_match_at` are returned for the selected mode
- local/offline matches are not included because they are not persisted

Example:

```bash
curl -k "https://localhost/api/v1/stats/leaderboard?mode=tournament&limit=10"
```

Example response:

```json
{
  "mode": "tournament",
  "count": 2,
  "results": [
    {
      "user_id": 7,
      "username": "alice",
      "wins": 5,
      "losses": 1,
      "win_rate": 0.833,
      "last_match_at": "2026-04-21T12:34:56Z"
    },
    {
      "user_id": 11,
      "username": "bob",
      "wins": 3,
      "losses": 2,
      "win_rate": 0.6,
      "last_match_at": "2026-04-21T11:10:00Z"
    }
  ]
}
```

## Match History

Endpoint:

```text
GET /api/v1/stats/history
```

Query parameters:
- `mode`: `all` | `online` | `tournament` (default: `all`)
- `limit`: `1..100` (default: `10`)

Auth:
- token required

Notes:
- returns history for the current logged-in user only
- only persisted finished matches are included
- local/offline matches are not included

Example:

```bash
curl -k "https://localhost/api/v1/stats/history?mode=all&limit=10" \
  -H "Authorization: Token TOKEN_VALUE"
```

Example response:

```json
{
  "mode": "all",
  "count": 2,
  "results": [
    {
      "match_id": 31,
      "ended_at": "2026-04-21T15:30:00Z",
      "mode": "tournament",
      "result": "win",
      "my_score": 11,
      "opponent_score": 7,
      "opponent": {
        "user_id": 18,
        "username": "bob"
      }
    }
  ]
}
```
