from django.db import migrations


USER_STATS_AGGREGATE_FIELDS = [
	"wins",
	"losses",
	"last_match_at",
	"online_wins",
	"online_losses",
	"online_last_match_at",
	"tournament_wins",
	"tournament_losses",
	"tournament_last_match_at",
]


def _reset_stats_aggregates(stats):
	stats.wins = 0
	stats.losses = 0
	stats.last_match_at = None
	stats.online_wins = 0
	stats.online_losses = 0
	stats.online_last_match_at = None
	stats.tournament_wins = 0
	stats.tournament_losses = 0
	stats.tournament_last_match_at = None


def _apply_match_result_to_stats(stats, result, ended_at, *, is_tournament_match):
	if ended_at is not None:
		stats.last_match_at = ended_at

	if result == "win":
		stats.wins += 1
	elif result == "loss":
		stats.losses += 1

	if is_tournament_match:
		if ended_at is not None:
			stats.tournament_last_match_at = ended_at
		if result == "win":
			stats.tournament_wins += 1
		elif result == "loss":
			stats.tournament_losses += 1
	else:
		if ended_at is not None:
			stats.online_last_match_at = ended_at
		if result == "win":
			stats.online_wins += 1
		elif result == "loss":
			stats.online_losses += 1


def backfill_split_user_stats(apps, schema_editor):
	UserStats = apps.get_model("game", "UserStats")
	MatchParticipant = apps.get_model("game", "MatchParticipant")
	db_alias = schema_editor.connection.alias

	stats_by_user_id = {
		stats.user_id: stats
		for stats in UserStats.objects.using(db_alias).all()
	}
	for stats in stats_by_user_id.values():
		_reset_stats_aggregates(stats)

	participant_rows = (
		MatchParticipant.objects.using(db_alias)
		.select_related("match", "user")
		.filter(match__status="finished", match__ended_at__isnull=False)
		.exclude(result__isnull=True)
		.order_by("match__ended_at", "match_id", "id")
	)

	for participant in participant_rows:
		stats = stats_by_user_id.get(participant.user_id)
		if stats is None:
			stats = UserStats(user_id=participant.user_id)
			_reset_stats_aggregates(stats)
			stats_by_user_id[participant.user_id] = stats
		_apply_match_result_to_stats(
			stats,
			participant.result,
			participant.match.ended_at,
			is_tournament_match=participant.match.tournament_id is not None,
		)

	for stats in stats_by_user_id.values():
		if stats._state.adding:
			stats.save(using=db_alias)
		else:
			stats.save(using=db_alias, update_fields=USER_STATS_AGGREGATE_FIELDS)


class Migration(migrations.Migration):

	dependencies = [
		("game", "0004_split_user_stats_by_mode"),
	]

	operations = [
		migrations.RunPython(backfill_split_user_stats, migrations.RunPython.noop),
	]
