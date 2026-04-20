from django.db import migrations, models


class Migration(migrations.Migration):
	dependencies = [
		("game", "0003_remove_match_tournament_id_match_tournament_and_more"),
	]

	operations = [
		migrations.AddField(
			model_name="userstats",
			name="online_last_match_at",
			field=models.DateTimeField(blank=True, null=True),
		),
		migrations.AddField(
			model_name="userstats",
			name="online_losses",
			field=models.PositiveIntegerField(default=0),
		),
		migrations.AddField(
			model_name="userstats",
			name="online_wins",
			field=models.PositiveIntegerField(default=0),
		),
		migrations.AddField(
			model_name="userstats",
			name="tournament_last_match_at",
			field=models.DateTimeField(blank=True, null=True),
		),
		migrations.AddField(
			model_name="userstats",
			name="tournament_losses",
			field=models.PositiveIntegerField(default=0),
		),
		migrations.AddField(
			model_name="userstats",
			name="tournament_wins",
			field=models.PositiveIntegerField(default=0),
		),
	]
