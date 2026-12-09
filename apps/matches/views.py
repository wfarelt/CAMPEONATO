from django.contrib import messages
from django.http import HttpResponseForbidden, JsonResponse
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.contrib.auth.decorators import login_required
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from apps.core.categories import get_active_championship, get_request_championship_category, get_request_tournament
from apps.matches.forms import MatchEventForm, MatchResultForm
from apps.matches.models import Match, MatchEvent
from apps.payments.models import RegistrationAccount
from apps.matches.services import build_home_context, build_matches_context, build_statistics_context
from apps.playoffs.services import get_tie_decision_label, get_tie_decision_score, get_tie_matches, resolve_tie
from apps.teams.models import Player
from apps.tournaments.forms import HomepageChampionshipForm
from apps.notifications.services import create_and_dispatch_notification
from apps.notifications.models import NotificationAudienceType, NotificationCategory
from apps.users.permissions import can_manage_match, can_manage_tournament
import logging

logger = logging.getLogger(__name__)


def _tournament_query(category, tournament):
    query = f"category={category}"
    if tournament is not None:
        query += f"&tournament={tournament.pk}"
    return query


def _match_team_players(team, match):
    players = team.players.all()
    if match.match_day_id and match.match_day.tournament_id:
        players = players.filter(
            tournament_roster_entries__tournament_team__tournament_id=match.match_day.tournament_id,
            tournament_roster_entries__is_active=True,
        )
    return players.order_by("number", "name")


def _registration_accounts_for_match(match):
    return {
        account.membership.team_id: account
        for account in RegistrationAccount.objects.filter(
            membership__tournament_id=match.match_day.tournament_id,
            membership__team_id__in=[match.home_team_id, match.away_team_id],
        ).select_related("membership").prefetch_related("payments")
    }


def home(request):
    category = get_request_championship_category(request)
    tournament = get_request_tournament(request, category)
    if request.method == "POST":
        nombre = request.POST.get("nombre", "").strip()
        correo = request.POST.get("correo", "").strip()
        mensaje = request.POST.get("mensaje", "").strip()
        if nombre and correo and mensaje:
            messages.success(request, "¡Mensaje enviado! Nos pondremos en contacto pronto.")
        else:
            messages.error(request, "Por favor completa todos los campos.")
        return redirect(f"{reverse('home')}?{_tournament_query(category, tournament)}")
    context = build_home_context(category=category, tournament=tournament)
    is_admin = getattr(request.user, "role", None) == "ADMIN" or request.user.is_superuser
    is_organizer = getattr(request.user, "role", None) == "ORGANIZER"
    if is_admin or is_organizer:
        active_championship = get_active_championship()
        form = HomepageChampionshipForm(
            user=request.user,
            initial={"tournament": active_championship},
        )
        if active_championship and not form.fields["tournament"].queryset.filter(pk=active_championship.pk).exists():
            form.initial.pop("tournament", None)
        context["active_championship_form"] = form
        context["has_active_championship_options"] = form.fields["tournament"].queryset.exists()
    return render(request, "home.html", context)


@login_required
def dashboard_view(request):
    category = get_request_championship_category(request)
    tournament = get_request_tournament(request, category)
    return render(request, "matches/dashboard.html", build_home_context(category=category, tournament=tournament))


@login_required
def matches_view(request):
    category = get_request_championship_category(request)
    tournament = get_request_tournament(request, category)
    selected_matchday_slug = request.GET.get("matchday")
    return render(
        request,
        "matches/matches.html",
        build_matches_context(category=category, selected_matchday_slug=selected_matchday_slug, tournament=tournament),
    )


@login_required
def statistics(request):
    if getattr(request.user, "role", None) == "PLAYER":
        return HttpResponseForbidden("No tienes permisos para ver estas estadisticas.")

    category = get_request_championship_category(request)
    tournament = get_request_tournament(request, category)
    return render(request, "matches/statistics.html", build_statistics_context(category=category, tournament=tournament))


@login_required
def match_detail_view(request, match_slug):
    category = get_request_championship_category(request)
    tournament = get_request_tournament(request, category)
    match_query = Match.objects.select_related("home_team", "away_team", "match_day__tournament").filter(
        slug=match_slug,
        home_team__category=category,
        away_team__category=category,
    )
    if tournament is not None:
        match_query = match_query.filter(match_day__tournament=tournament)
    match = get_object_or_404(match_query)
    home_players = list(_match_team_players(match.home_team, match))
    away_players = list(_match_team_players(match.away_team, match))
    financial_access = bool(
        match.match_day_id and match.match_day.tournament_id
        and can_manage_tournament(request.user, match.match_day.tournament)
    )
    accounts = _registration_accounts_for_match(match) if financial_access else {}
    return render(request, "matches/match_detail.html", {
        "match": match,
        "home_players": home_players,
        "away_players": away_players,
        "home_padding": range(max(0, 19 - len(home_players))),
        "away_padding": range(max(0, 19 - len(away_players))),
        "home_registration_account": accounts.get(match.home_team_id),
        "away_registration_account": accounts.get(match.away_team_id),
        "financial_access": financial_access,
    })


@login_required
@require_GET
@never_cache
def match_registration_summary(request, match_slug):
    match = get_object_or_404(Match.objects.select_related("match_day__tournament"), slug=match_slug)
    if not match.match_day_id or not can_manage_tournament(request.user, match.match_day.tournament):
        return HttpResponseForbidden("No tienes permisos para consultar estos saldos.")
    accounts = _registration_accounts_for_match(match)

    def summary(team_id):
        account = accounts.get(team_id)
        if account is None:
            return None
        return {
            "amount": str(account.agreed_amount),
            "paid": str(account.total_paid),
            "balance": str(account.balance),
            "status": account.payment_status,
        }

    return JsonResponse({"home": summary(match.home_team_id), "away": summary(match.away_team_id)})


@login_required
def match_result_view(request, match_slug):
    category = get_request_championship_category(request)
    tournament = get_request_tournament(request, category)
    match_query = Match.objects.select_related("home_team", "away_team", "match_day").filter(
        slug=match_slug,
        home_team__category=category,
        away_team__category=category,
    )
    if tournament is not None:
        match_query = match_query.filter(match_day__tournament=tournament)
    match = get_object_or_404(match_query)
    can_edit_results = can_manage_match(request.user, match)
    if request.method == "POST" and not can_edit_results:
        return HttpResponseForbidden("No tienes permisos para registrar resultados en este partido.")
    players = Player.objects.filter(team__in=[match.home_team, match.away_team]).select_related("team")
    if match.match_day_id and match.match_day.tournament_id:
        players = players.filter(
            tournament_roster_entries__tournament_team__tournament_id=match.match_day.tournament_id,
            tournament_roster_entries__is_active=True,
        )
    players = players.order_by(
        "team__name",
        "name",
    )
    events = match.events.select_related("player", "team").order_by("-created_at", "-id")
    match_form = MatchResultForm(instance=match)
    event_form = MatchEventForm(players=players)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "save_match":
            match_form = MatchResultForm(request.POST, instance=match)
            if match_form.is_valid():
                # Detect status change to 'finished' to send notification
                new_status = match_form.cleaned_data.get("status")
                was_finished = match.status == "finished"
                match_form.save()

                # Send notification when the saved status is 'finished'
                if new_status == "finished":
                    # Build absolute URL to match detail
                    try:
                        detail_path = reverse("match_detail", kwargs={"match_slug": match.slug})
                        detail_url = request.build_absolute_uri(detail_path)
                    except Exception:
                        detail_url = ""
                    # Build message with jornada (match_day), teams and result
                    match.refresh_from_db()
                    if match.match_day and getattr(match.match_day, "description", ""):
                        matchday_label = match.match_day.description
                    elif match.match_day and getattr(match.match_day, "date", None):
                        matchday_label = match.match_day.date.strftime("%d-%m-%Y")
                    else:
                        matchday_label = ""
                    title = "Partido finalizado"
                    message = f"Jornada {matchday_label}: {match.home_team.name} {match.home_score} - {match.away_score} {match.away_team.name}"
                    push_url = detail_url or ""
                    logger.warning("Dispatching match-finished notification: title=%s message=%s url=%s", title, message, push_url)
                    try:
                        create_and_dispatch_notification(
                            title=title,
                            message=message,
                            category=NotificationCategory.MATCH,
                            audience_type=NotificationAudienceType.TEAM,
                            target_teams=[match.home_team, match.away_team],
                            created_by=request.user if hasattr(request, "user") else None,
                            send_push=True,
                            push_url=push_url,
                        )
                    except Exception as exc:  # pragma: no cover - defensive logging
                        logger.exception("Failed to dispatch match-finished notification: %s", exc)
                        # continue without failing the request

                playoff_link = getattr(match, "playoff_link", None)
                if playoff_link:
                    tie = playoff_link.tie
                    tie_matches = get_tie_matches(tie)
                    if tie_matches and all(tie_match.status == "finished" for tie_match in tie_matches):
                        home_score, away_score = get_tie_decision_score(tie)
                        if (
                            home_score == away_score
                            and tie.playoff.settings.penalties_on_aggregate_tie
                            and not tie.playoff.settings.sporting_advantage_on_tie
                        ):
                            messages.warning(
                                request,
                                f"La llave quedó empatada en {get_tie_decision_label(tie)}. Registra los penales desde el cuadro de playoffs.",
                            )
                            return redirect(f"{reverse('playoffs')}?{_tournament_query(category, tie.playoff.tournament)}")
                        try:
                            resolved_tie = resolve_tie(tie)
                        except ValidationError as error:
                            for error_message in error.messages:
                                messages.error(request, error_message)
                            return redirect(f"{reverse('playoffs')}?{_tournament_query(category, tie.playoff.tournament)}")
                        messages.success(request, f"Llave definida. Clasifica {resolved_tie.winner.name}.")
                        return redirect(f"{reverse('playoffs')}?{_tournament_query(category, tie.playoff.tournament)}")

                    return redirect(f"{reverse('matches')}?{_tournament_query(category, tournament)}")

                return redirect(f"{reverse('matches')}?{_tournament_query(category, tournament)}")

        elif action == "add_event":
            event_form = MatchEventForm(request.POST, players=players)
            if event_form.is_valid():
                event_type = request.POST.get("event_type") or MatchEvent.GOAL
                created_event = event_form.save(commit=False)
                created_event.match = match
                created_event.event_type = event_type
                created_event.team = created_event.player.team
                with transaction.atomic():
                    created_event.save()
                    if event_type == MatchEvent.GOAL:
                        Player.objects.filter(pk=created_event.player_id).update(goals_scored=F("goals_scored") + 1)
                        if created_event.team_id == match.home_team_id:
                            Match.objects.filter(pk=match.pk).update(home_score=F("home_score") + 1)
                        else:
                            Match.objects.filter(pk=match.pk).update(away_score=F("away_score") + 1)
                result_url = reverse("match_result", kwargs={"match_slug": match.slug})
                return redirect(f"{result_url}?{_tournament_query(category, tournament)}")

        elif action == "delete_event":
            event = get_object_or_404(MatchEvent, pk=request.POST.get("event_id"), match=match)
            with transaction.atomic():
                if event.event_type == MatchEvent.GOAL:
                    Player.objects.filter(pk=event.player_id, goals_scored__gt=0).update(goals_scored=F("goals_scored") - 1)
                    if event.team_id == match.home_team_id and match.home_score > 0:
                        Match.objects.filter(pk=match.pk, home_score__gt=0).update(home_score=F("home_score") - 1)
                    elif event.team_id == match.away_team_id and match.away_score > 0:
                        Match.objects.filter(pk=match.pk, away_score__gt=0).update(away_score=F("away_score") - 1)
                event.delete()
            result_url = reverse("match_result", kwargs={"match_slug": match.slug})
            return redirect(f"{result_url}?{_tournament_query(category, tournament)}")

        else:
            match_form = MatchResultForm(instance=match)
            event_form = MatchEventForm(players=players)

    return render(
        request,
        "matches/match_result.html",
        {
            "match": Match.objects.select_related("home_team", "away_team", "match_day").prefetch_related(
                "events__player",
                "events__team",
            ).get(pk=match.pk),
            "match_form": match_form,
            "event_form": event_form,
            "events": events,
            "goal_events": events.filter(event_type=MatchEvent.GOAL),
            "card_events": events.filter(event_type__in=[MatchEvent.YELLOW_CARD, MatchEvent.RED_CARD]),
            "players": players,
            "can_edit_results": can_edit_results,
        },
    )
