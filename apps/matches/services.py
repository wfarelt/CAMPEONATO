"""Business logic for matches app."""

from django.db.models import Q, Sum, Count

from apps.matches.models import Match, MatchEvent
from apps.playoffs.models import Playoff, PlayoffMatch, PlayoffTie
from apps.playoffs.services import (
	get_tie_aggregate,
	get_tie_decision_label,
	get_tie_decision_score,
	get_tie_match,
	get_teams_classified,
)
from apps.sponsors.models import Sponsor
from apps.standings.services import build_standings
from apps.standings.selectors import get_last_results
from apps.teams.models import Player
from apps.tournaments.models import MatchDay


DEFAULT_TEAM_LOGO = "/static/tournament/img/default_logo.jpg"


def _get_image_url_or_default(image_field, default_url):
	if not image_field:
		return default_url

	try:
		if image_field.storage.exists(image_field.name):
			return image_field.url
	except (FileNotFoundError, OSError, ValueError):
		pass

	return default_url


def get_top_scoring_teams(category, limit=5, tournament=None):
	"""Return teams ordered by goals scored in finished matches."""
	finished_matches = Match.objects.filter(
		home_team__category=category,
		away_team__category=category,
		status="finished",
	).select_related("home_team", "away_team")
	if tournament is not None:
		finished_matches = finished_matches.filter(match_day__tournament=tournament)

	teams_data = {}

	for match in finished_matches:
		home_team = match.home_team
		away_team = match.away_team

		if home_team.id not in teams_data:
			teams_data[home_team.id] = {
				"team_name": home_team.name,
				"team_logo": home_team.logo.url if home_team.logo else DEFAULT_TEAM_LOGO,
				"goals": 0,
			}

		if away_team.id not in teams_data:
			teams_data[away_team.id] = {
				"team_name": away_team.name,
				"team_logo": away_team.logo.url if away_team.logo else DEFAULT_TEAM_LOGO,
				"goals": 0,
			}

		teams_data[home_team.id]["goals"] += match.home_score
		teams_data[away_team.id]["goals"] += match.away_score

	sorted_teams = sorted(
		teams_data.values(),
		key=lambda item: (-item["goals"], item["team_name"]),
	)[:limit]

	for position, team in enumerate(sorted_teams, start=1):
		team["position"] = position

	return sorted_teams


def get_best_goalkeepers(category, limit=5, tournament=None):
	"""Retorna equipos con menos goles recibidos (mejores arqueros)."""
	finished_matches = Match.objects.filter(
		home_team__category=category,
		away_team__category=category,
		status="finished"
	).select_related("home_team", "away_team")
	if tournament is not None:
		finished_matches = finished_matches.filter(match_day__tournament=tournament)
	
	teams_data = {}
	
	for match in finished_matches:
		home_team = match.home_team
		away_team = match.away_team
		
		if home_team.id not in teams_data:
			teams_data[home_team.id] = {"team": home_team, "goals_against": 0, "matches": 0}
		if away_team.id not in teams_data:
			teams_data[away_team.id] = {"team": away_team, "goals_against": 0, "matches": 0}
		
		teams_data[home_team.id]["goals_against"] += match.away_score
		teams_data[home_team.id]["matches"] += 1
		
		teams_data[away_team.id]["goals_against"] += match.home_score
		teams_data[away_team.id]["matches"] += 1
	
	sorted_teams = sorted(
		teams_data.values(),
		key=lambda x: x["goals_against"]
	)[:limit]
	
	return sorted_teams


def get_top_scorers(category, limit=10, tournament=None):
	"""Return top goal scorers from players in the selected category."""
	players = Player.objects.filter(team__category=category).select_related("team")
	if tournament is not None:
		players = players.filter(team__tournament_memberships__tournament=tournament)
		tournament_goal_counts = dict(
			MatchEvent.objects.filter(
				match__match_day__tournament=tournament,
				match__status="finished",
				event_type=MatchEvent.GOAL,
				player__team__category=category,
			)
			.values("player_id")
			.annotate(total=Count("id"))
			.values_list("player_id", "total")
		)
		top_players = sorted(players, key=lambda player: (-tournament_goal_counts.get(player.pk, 0), player.name))[:limit]
	else:
		top_players = players.order_by("-goals_scored", "name")[:limit]

	ranking = []
	for position, player in enumerate(top_players, start=1):
		ranking.append(
			{
				"position": position,
				"player_name": player.name,
				"team_name": player.team.name,
				"team_logo": player.team.logo.url if player.team.logo else DEFAULT_TEAM_LOGO,
				"player_photo": _get_image_url_or_default(player.photo, DEFAULT_TEAM_LOGO),
				"goals": tournament_goal_counts.get(player.pk, 0) if tournament is not None else player.goals_scored,
			}
		)

	return ranking


def build_home_context(category, tournament=None):
	matchdays = MatchDay.objects.filter(category=category, is_visible=True)
	category_matches = Match.objects.filter(home_team__category=category, away_team__category=category)
	if tournament is not None:
		matchdays = matchdays.filter(tournament=tournament)
		category_matches = category_matches.filter(match_day__tournament=tournament)
	matchdays = matchdays.prefetch_related("matches__home_team", "matches__away_team")
	scheduled_matchday_id = Match.objects.filter(
		home_team__category=category,
		away_team__category=category,
		status="scheduled",
		match_day__isnull=False,
		match_day__is_visible=True,
	).order_by("date", "match_day_id").values_list("match_day_id", flat=True).first()
	if tournament is not None:
		scheduled_matchday_id = Match.objects.filter(
			home_team__category=category,
			away_team__category=category,
			status="scheduled",
			match_day__tournament=tournament,
			match_day__is_visible=True,
		).order_by("date", "match_day_id").values_list("match_day_id", flat=True).first()
	next_matchday = matchdays.filter(id=scheduled_matchday_id).first() if scheduled_matchday_id else None
	latest_matchday = next_matchday or matchdays.first()
	finished_matches = category_matches.filter(status="finished")
	scheduled_matches = category_matches.filter(status="scheduled")
	goals_data = finished_matches.aggregate(home_goals=Sum("home_score"), away_goals=Sum("away_score"))
	total_goals = (goals_data["home_goals"] or 0) + (goals_data["away_goals"] or 0)
	next_match = scheduled_matches.select_related("home_team", "away_team").order_by("date", "time").first()

	timeline_matches = []
	timeline_title = "Ultima Jornada"
	featured_match = None

	if latest_matchday and latest_matchday.matches.exists():
		matches_qs = latest_matchday.matches.select_related("home_team", "away_team").order_by("time")
		timeline_title = latest_matchday.description or f"Jornada del {latest_matchday.date.strftime('%d/%m/%Y')}"
	else:
		latest_match_date = category_matches.filter(match_day__is_visible=True).order_by("-date").values_list("date", flat=True).first()
		matches_qs = Match.objects.none()
		if latest_match_date:
			matches_qs = category_matches.filter(date=latest_match_date, match_day__is_visible=True).select_related("home_team", "away_team").order_by("time")
			timeline_title = f"Jornada del {latest_match_date.strftime('%d/%m/%Y')}"

	for match in matches_qs:
		is_finished = match.status == "finished"
		if match.match_day:
			matchday_label = match.match_day.description or f"Jornada {match.match_day.date.strftime('%d/%m/%Y')}"
		else:
			matchday_label = f"Jornada {match.date.strftime('%d/%m/%Y')}"
		timeline_matches.append(
			{
				"slug": match.slug,
				"home_team": match.home_team.name,
				"away_team": match.away_team.name,
				"home_logo": match.home_team.logo.url if match.home_team.logo else DEFAULT_TEAM_LOGO,
				"away_logo": match.away_team.logo.url if match.away_team.logo else DEFAULT_TEAM_LOGO,
				"home_score": match.home_score if is_finished else "-",
				"away_score": match.away_score if is_finished else "-",
				"status": "Finalizado" if is_finished else "Programado",
				"date": match.date.strftime("%d/%m/%Y"),
				"time": match.time.strftime("%H:%M"),
				"court": match.get_court_display(),
				"matchday_label": matchday_label,
				"is_finished": is_finished,
			}
		)

	if matches_qs.exists():
		highlighted = matches_qs.filter(status="finished").order_by("-time").first() or matches_qs.order_by("time").first()
		is_finished = highlighted.status == "finished"
		featured_match = {
			"slug": highlighted.slug,
			"home_team": highlighted.home_team.name,
			"away_team": highlighted.away_team.name,
			"home_logo": highlighted.home_team.logo.url if highlighted.home_team.logo else None,
			"away_logo": highlighted.away_team.logo.url if highlighted.away_team.logo else None,
			"home_score": highlighted.home_score if is_finished else "-",
			"away_score": highlighted.away_score if is_finished else "-",
			"status": "FINALIZADO" if is_finished else "PROGRAMADO",
			"status_class": "text-accent-green bg-accent-green/20" if is_finished else "text-primary bg-primary/20",
			"date": highlighted.date.strftime("%d/%m/%Y"),
			"time": highlighted.time.strftime("%H:%M"),
			"is_finished": is_finished,
		}

	quick_standings = build_standings(category=category, include_adjustments=True, tournament=tournament)[:5]
	full_standings = build_standings(category=category, include_adjustments=True, tournament=tournament)
	teams_classified = get_teams_classified(category, tournament=tournament)
	playoff_rounds = build_home_playoff_context(category, tournament=tournament)
	top_scorers = get_top_scorers(category=category, limit=10, tournament=tournament)
	top_scoring_teams = get_top_scoring_teams(category=category, limit=5, tournament=tournament)
	sponsors = list(Sponsor.objects.filter(is_active=True).only("name", "image").order_by("name"))

	matches_by_court = []
	court_order = {}
	for match in timeline_matches:
		court = match["court"]
		if court not in court_order:
			court_order[court] = {"court_name": court, "matches": []}
			matches_by_court.append(court_order[court])
		court_order[court]["matches"].append(match)

	matchday_date_obj = latest_matchday.date if latest_matchday else None
	matchday_slug = latest_matchday.slug if latest_matchday else None

	return {
		"timeline_title": timeline_title,
		"timeline_matches": timeline_matches,
		"matches_by_court": matches_by_court,
		"full_standings": full_standings,
		"playoff_rounds": playoff_rounds,
		"teams_classified": teams_classified,
		"top_scorers": top_scorers,
		"matchday_date_obj": matchday_date_obj,
		"matchday_slug": matchday_slug,
		"featured_match": featured_match,
		"summary_cards": [
			{"label": "Partidos Totales", "value": category_matches.count()},
			{"label": "Finalizados", "value": finished_matches.count()},
			{"label": "Programados", "value": scheduled_matches.count()},
			{"label": "Goles", "value": total_goals},
		],
		"next_match": {
			"home_team": next_match.home_team.name,
			"away_team": next_match.away_team.name,
			"date": next_match.date.strftime("%d/%m/%Y"),
			"time": next_match.time.strftime("%H:%M"),
			"court": next_match.get_court_display(),
		} if next_match else None,
		"top_scoring_teams": top_scoring_teams,
		"quick_standings": quick_standings,
		"sponsors": sponsors,
	}


def build_home_playoff_context(category, tournament=None):
	playoffs = Playoff.objects.filter(category=category, is_active=True)
	if tournament is not None:
		playoffs = playoffs.filter(tournament=tournament)
	playoff = playoffs.prefetch_related(
		"ties__home_team",
		"ties__away_team",
		"ties__match_links__match",
	).first()
	if not playoff:
		return []

	main_rounds = [
		(round_code, label)
		for round_code, label in PlayoffTie.ROUND_CHOICES
		if round_code != PlayoffTie.THIRD_PLACE
	]
	ties_by_round = {}
	for tie in playoff.ties.all():
		first_leg = get_tie_match(tie, PlayoffMatch.FIRST) or get_tie_match(tie, PlayoffMatch.SINGLE)
		second_leg = get_tie_match(tie, PlayoffMatch.SECOND)
		home_goals, away_goals = get_tie_aggregate(tie)
		home_decision_score, away_decision_score = get_tie_decision_score(tie)

		def score_for(match, team):
			if not match or match.status != "finished":
				return "—"
			if match.home_team_id == team.id:
				return match.home_score
			if match.away_team_id == team.id:
				return match.away_score
			return "—"

		ties_by_round.setdefault(tie.round, []).append(
			{
				"home_team": tie.home_team.name if tie.home_team else "Por definir",
				"away_team": tie.away_team.name if tie.away_team else "Por definir",
				"is_bye": tie.is_bye,
				"bye_team": tie.winner.name if tie.is_bye and tie.winner else None,
				"home_logo": tie.home_team.logo.url if tie.home_team and tie.home_team.logo else DEFAULT_TEAM_LOGO,
				"away_logo": tie.away_team.logo.url if tie.away_team and tie.away_team.logo else DEFAULT_TEAM_LOGO,
				"first_leg_label": "IDA" if second_leg else "PARTIDO",
				"has_second_leg": second_leg is not None,
				"home_first_score": score_for(first_leg, tie.home_team) if tie.home_team else "—",
				"away_first_score": score_for(first_leg, tie.away_team) if tie.away_team else "—",
				"home_second_score": score_for(second_leg, tie.home_team) if tie.home_team else "—",
				"away_second_score": score_for(second_leg, tie.away_team) if tie.away_team else "—",
				"home_aggregate": home_goals,
				"away_aggregate": away_goals,
				"home_decision_score": home_decision_score,
				"away_decision_score": away_decision_score,
				"decision_label": get_tie_decision_label(tie),
				"winner": tie.winner.name if tie.winner else None,
				"decided_by_penalties": tie.decided_by_penalties,
				"home_penalties": tie.home_penalties,
				"away_penalties": tie.away_penalties,
			}
		)

	current_round = next(
		(
			round_code
			for round_code, _ in main_rounds
			if round_code in ties_by_round and any(not tie.winner for tie in playoff.ties.all() if tie.round == round_code)
		),
		PlayoffTie.FINAL,
	)
	label = dict(main_rounds)[current_round]
	rounds = [{"label": label, "ties": ties_by_round.get(current_round, []), "is_auxiliary": False}]
	third_place_ties = ties_by_round.get(PlayoffTie.THIRD_PLACE, [])
	if third_place_ties:
		rounds.append(
			{
				"label": dict(PlayoffTie.ROUND_CHOICES)[PlayoffTie.THIRD_PLACE],
				"ties": third_place_ties,
				"is_auxiliary": True,
			}
		)
	return rounds


def build_matches_context(category, selected_matchday_slug=None, tournament=None):
	matches_scope = Match.objects.filter(
		home_team__category=category,
		away_team__category=category,
	).filter(Q(match_day__isnull=True) | Q(match_day__is_visible=True))
	matchdays = MatchDay.objects.filter(category=category, is_visible=True)
	if tournament is not None:
		matches_scope = matches_scope.filter(match_day__tournament=tournament)
		matchdays = matchdays.filter(tournament=tournament)
	matches_pending = matches_scope.filter(status="scheduled").order_by("court", "time")
	matches_finished = matches_scope.filter(status="finished").order_by("date", "time")

	selected_matchday = None
	if selected_matchday_slug:
		selected_matchday = matchdays.filter(slug=selected_matchday_slug).first()
	else:
		# Default to the most recent matchday that has finished matches
		last_matchday_id = matches_finished.filter(match_day__isnull=False).order_by("-match_day__date", "-match_day__id").values_list("match_day_id", flat=True).first()
		if last_matchday_id:
			selected_matchday = matchdays.filter(id=last_matchday_id).first()

	if selected_matchday:
		matches_finished = matches_finished.filter(match_day=selected_matchday)

	matches_pending_list = []
	for match in matches_pending:
		if match.match_day:
			matchday_label = match.match_day.description or f"Jornada {match.match_day.date.strftime('%d/%m/%Y')}"
		else:
			matchday_label = f"Jornada {match.date.strftime('%d/%m/%Y')}"

		matches_pending_list.append(
			{
				"slug": match.slug,
				"home_team": match.home_team.name,
				"home_team_logo": match.home_team.logo.url if match.home_team.logo else DEFAULT_TEAM_LOGO,
				"home_team_last_results": get_last_results(
					match.home_team,
					exclude_match=match,
					category=category,
					tournament=tournament,
				),
				"away_team": match.away_team.name,
				"away_team_logo": match.away_team.logo.url if match.away_team.logo else DEFAULT_TEAM_LOGO,
				"away_team_last_results": get_last_results(
					match.away_team,
					exclude_match=match,
					category=category,
					tournament=tournament,
				),
				"matchday_label": matchday_label,
				"court": match.get_court_display(),
				"date": match.date,
				"time": match.time.strftime('%H:%M'),
			}
		)

	return {
		"matches_pending": matches_pending_list,
		"matches_finished": matches_finished,
		"matchdays": matchdays,
		"selected_matchday_slug": selected_matchday.slug if selected_matchday else "",
	}


def build_statistics_context(category, tournament=None):
	matches_scope = Match.objects.filter(home_team__category=category, away_team__category=category)
	if tournament is not None:
		matches_scope = matches_scope.filter(match_day__tournament=tournament)
	finished_matches = matches_scope.filter(status="finished")
	finished_count = finished_matches.count()
	goals_data = finished_matches.aggregate(home_goals=Sum("home_score"), away_goals=Sum("away_score"))
	total_goals = (goals_data["home_goals"] or 0) + (goals_data["away_goals"] or 0)
	avg_goals_per_match = (total_goals / finished_count) if finished_count else 0
	total_yellow_cards = MatchEvent.objects.filter(match__in=finished_matches, event_type=MatchEvent.YELLOW_CARD).count()
	total_red_cards = MatchEvent.objects.filter(match__in=finished_matches, event_type=MatchEvent.RED_CARD).count()
	avg_yellow_cards_per_match = (total_yellow_cards / finished_count) if finished_count else 0
	avg_red_cards_per_match = (total_red_cards / finished_count) if finished_count else 0
	
	best_gk = get_best_goalkeepers(category, limit=5, tournament=tournament)
	top_scorers = get_top_scorers(category, limit=5, tournament=tournament)

	# Top players by yellow cards
	top_yellow_qs = MatchEvent.objects.filter(
		match__home_team__category=category,
		match__away_team__category=category,
		match__status="finished",
		event_type=MatchEvent.YELLOW_CARD,
	)
	if tournament is not None:
		top_yellow_qs = top_yellow_qs.filter(match__match_day__tournament=tournament)
	top_yellow_qs = (
		top_yellow_qs.values("player__id", "player__name", "player__team__name")
		.annotate(yellow_cards=Count("id"))
		.order_by("-yellow_cards", "player__name")[:5]
	)

	top_yellow_cards = [
		{
			"player_name": item["player__name"],
			"team_name": item["player__team__name"],
			"yellow_cards": item["yellow_cards"],
		}
		for item in top_yellow_qs
	]

	# Top players by red cards
	top_red_qs = MatchEvent.objects.filter(
		match__home_team__category=category,
		match__away_team__category=category,
		match__status="finished",
		event_type=MatchEvent.RED_CARD,
	)
	if tournament is not None:
		top_red_qs = top_red_qs.filter(match__match_day__tournament=tournament)
	top_red_qs = (
		top_red_qs.values("player__id", "player__name", "player__team__name")
		.annotate(red_cards=Count("id"))
		.order_by("-red_cards", "player__name")[:5]
	)

	top_red_cards = [
		{
			"player_name": item["player__name"],
			"team_name": item["player__team__name"],
			"red_cards": item["red_cards"],
		}
		for item in top_red_qs
	]

	return {
		"total_matches": matches_scope.count(),
		"total_goals": total_goals,
		"avg_goals_per_match": avg_goals_per_match,
		"total_yellow_cards": total_yellow_cards,
		"avg_yellow_cards_per_match": avg_yellow_cards_per_match,
		"total_red_cards": total_red_cards,
		"avg_red_cards_per_match": avg_red_cards_per_match,
		"best_goalkeepers": best_gk,
		"top_scorers": top_scorers,
		"top_yellow_cards": top_yellow_cards,
		"top_red_cards": top_red_cards,
	}
