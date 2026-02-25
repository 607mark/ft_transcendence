# Stats Aggregation (Strategy)

## Decision
Use **stored stats** in `user_stats`, with values updated after each match.

## Rationale
- Fast leaderboard queries (no heavy aggregation on every request).
- Easy to display user stats on profile pages.
- Keeps tournament and match history storage separate from derived metrics.

## Source of Truth
- Source data: `matches` and `match_participants`.
- Derived and stored in: `user_stats`.

## Update Rules
- After each finished match:
  - Increment `wins` or `losses` for each participant.
  - Update `last_match_at` to match end time.
  - Optionally update `rank` or `level` if used.

## Rebuild Strategy
- If stats become inconsistent, recompute by aggregating `match_participants`.

## Notes
- For tournaments, stats updates follow the same rule after each match.
- This is an MVP decision; can switch to computed stats later if needed.
