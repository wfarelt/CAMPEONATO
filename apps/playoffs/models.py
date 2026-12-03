"""Models for playoff rules, brackets, and knockout ties."""

from django.core.exceptions import ValidationError
from django.db import models

from apps.core.categories import get_championship_label
from apps.core.choices import CHAMPIONSHIP_CATEGORY_CHOICES


class LeagueSettings(models.Model):
    STANDARD = "standard"
    WITH_REPECHAGE = "with_repechage"
    FORMAT_CHOICES = [
        (STANDARD, "Estándar - Todos van a playoff"),
        (WITH_REPECHAGE, "Con Repechaje - Top directo + Repechaje"),
    ]

    tournament = models.ForeignKey(
        "tournaments.Tournament",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="playoff_settings",
        verbose_name="Campeonato",
    )
    category = models.CharField(max_length=20, choices=CHAMPIONSHIP_CATEGORY_CHOICES)
    teams_classified = models.PositiveIntegerField(default=8)
    playoffs_enabled = models.BooleanField(default=False)
    third_place_match = models.BooleanField(default=True)
    playoffs_home_and_away = models.BooleanField(default=False)
    final_home_and_away = models.BooleanField(default=False)
    penalties_on_aggregate_tie = models.BooleanField(default=True)
    sporting_advantage_on_tie = models.BooleanField(default=False)
    replay_on_aggregate_tie = models.BooleanField(default=False)
    playoff_format = models.CharField(
        max_length=20,
        choices=FORMAT_CHOICES,
        default=STANDARD,
        verbose_name="Formato de playoff"
    )
    direct_qualified = models.PositiveIntegerField(
        default=8,
        verbose_name="Equipos clasificados directamente"
    )
    repechage_teams = models.PositiveIntegerField(
        default=0,
        verbose_name="Equipos en repechaje"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuracion de liga"
        verbose_name_plural = "Configuraciones de liga"
        ordering = ["category", "tournament__season"]
        constraints = [
            models.UniqueConstraint(
                fields=["category"],
                condition=models.Q(tournament__isnull=True),
                name="unique_legacy_playoff_settings_per_category",
            ),
            models.UniqueConstraint(
                fields=["tournament"],
                condition=models.Q(tournament__isnull=False),
                name="unique_playoff_settings_per_tournament",
            ),
        ]

    def __str__(self):
        if self.tournament_id:
            return f"{self.tournament.name} - {self.tournament.season}"
        return get_championship_label(self.category)

    def clean(self):
        super().clean()
        if self.teams_classified < 2 or self.teams_classified > 64:
            raise ValidationError({"teams_classified": "La cantidad de clasificados debe estar entre 2 y 64."})
        if self.tournament_id and self.tournament.category != self.category:
            raise ValidationError({"tournament": "El campeonato debe pertenecer a la misma categoría de la configuración."})


class Playoff(models.Model):
    REPECHAGE = "repechage"
    FINAL = "final"
    PHASE_CHOICES = [
        (REPECHAGE, "Repechaje"),
        (FINAL, "Final"),
    ]

    tournament = models.ForeignKey(
        "tournaments.Tournament",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="playoffs",
        verbose_name="Campeonato",
    )
    category = models.CharField(max_length=20, choices=CHAMPIONSHIP_CATEGORY_CHOICES)
    settings = models.ForeignKey(LeagueSettings, on_delete=models.PROTECT, related_name="playoffs")
    is_active = models.BooleanField(default=True)
    phase = models.CharField(
        max_length=20,
        choices=PHASE_CHOICES,
        default=FINAL,
        verbose_name="Fase del playoff"
    )
    parent_playoff = models.ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="next_phase",
        verbose_name="Playoff previo (repechaje)"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Cuadro de playoffs"
        verbose_name_plural = "Cuadros de playoffs"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["category"],
                condition=models.Q(is_active=True, tournament__isnull=True),
                name="one_active_legacy_playoff_per_category",
            ),
            models.UniqueConstraint(
                fields=["tournament", "phase"],
                condition=models.Q(is_active=True, tournament__isnull=False),
                name="one_active_playoff_per_tournament_phase",
            ),
        ]

    def __str__(self):
        phase_label = self.get_phase_display()
        return f"Playoffs {get_championship_label(self.category)} - {phase_label}"

    def clean(self):
        super().clean()
        if self.settings_id and self.settings.category != self.category:
            raise ValidationError({"settings": "La configuracion debe pertenecer a la misma categoria."})
        if self.tournament_id and self.tournament.category != self.category:
            raise ValidationError({"tournament": "El campeonato debe pertenecer a la misma categoria del cuadro."})
        if self.settings_id and self.settings.tournament_id != self.tournament_id:
            raise ValidationError({"settings": "La configuracion debe pertenecer a este campeonato."})


class PlayoffTie(models.Model):
    ROUND_OF_64 = "round_of_64"
    ROUND_OF_32 = "round_of_32"
    ROUND_OF_16 = "round_of_16"
    QUARTERFINAL = "quarterfinal"
    SEMIFINAL = "semifinal"
    THIRD_PLACE = "third_place"
    FINAL = "final"
    REPECHAGE_ROUND = "repechage"
    ROUND_CHOICES = [
        (ROUND_OF_64, "Ronda de 64"),
        (ROUND_OF_32, "Ronda de 32"),
        (ROUND_OF_16, "Octavos de final"),
        (QUARTERFINAL, "Cuartos de final"),
        (SEMIFINAL, "Semifinal"),
        (THIRD_PLACE, "Tercer puesto"),
        (FINAL, "Final"),
        (REPECHAGE_ROUND, "Repechaje"),
    ]

    playoff = models.ForeignKey(Playoff, on_delete=models.CASCADE, related_name="ties")
    round = models.CharField(max_length=20, choices=ROUND_CHOICES)
    position = models.PositiveSmallIntegerField()
    home_team = models.ForeignKey("teams.Team", on_delete=models.PROTECT, related_name="playoff_home_ties", null=True, blank=True)
    away_team = models.ForeignKey("teams.Team", on_delete=models.PROTECT, related_name="playoff_away_ties", null=True, blank=True)
    winner = models.ForeignKey("teams.Team", on_delete=models.PROTECT, related_name="won_playoff_ties", null=True, blank=True)
    loser = models.ForeignKey("teams.Team", on_delete=models.PROTECT, related_name="lost_playoff_ties", null=True, blank=True)
    home_penalties = models.PositiveSmallIntegerField(null=True, blank=True)
    away_penalties = models.PositiveSmallIntegerField(null=True, blank=True)
    decided_by_penalties = models.BooleanField(default=False)
    is_bye = models.BooleanField(default=False)
    next_tie = models.ForeignKey("self", on_delete=models.SET_NULL, related_name="previous_ties", null=True, blank=True)
    next_slot = models.CharField(max_length=4, choices=[("home", "Local"), ("away", "Visitante")], blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Llave de playoffs"
        verbose_name_plural = "Llaves de playoffs"
        ordering = ["round", "position"]
        constraints = [
            models.UniqueConstraint(fields=["playoff", "round", "position"], name="unique_playoff_tie_position"),
            models.CheckConstraint(
                condition=models.Q(home_team__isnull=True) | ~models.Q(home_team=models.F("away_team")),
                name="playoff_tie_teams_are_different",
            ),
        ]

    def __str__(self):
        return f"{self.get_round_display()} {self.position} - {self.playoff}"

    @property
    def first_leg(self):
        if hasattr(self, "_first_leg_cache"):
            return self._first_leg_cache
        link = self.match_links.select_related("match").filter(leg=PlayoffMatch.FIRST).first()
        link = link or self.match_links.select_related("match").filter(leg=PlayoffMatch.SINGLE).first()
        self._first_leg_cache = link.match if link else None
        return self._first_leg_cache

    @property
    def second_leg(self):
        if hasattr(self, "_second_leg_cache"):
            return self._second_leg_cache
        link = self.match_links.select_related("match").filter(leg=PlayoffMatch.SECOND).first()
        self._second_leg_cache = link.match if link else None
        return self._second_leg_cache

    def clean(self):
        super().clean()
        team_ids = {self.home_team_id, self.away_team_id}
        if self.winner_id and self.winner_id not in team_ids:
            raise ValidationError({"winner": "El ganador debe participar en la llave."})
        if self.loser_id and self.loser_id not in team_ids:
            raise ValidationError({"loser": "El perdedor debe participar en la llave."})
        if self.winner_id and self.winner_id == self.loser_id:
            raise ValidationError({"loser": "Ganador y perdedor deben ser equipos distintos."})
        if self.decided_by_penalties:
            if self.home_penalties is None or self.away_penalties is None:
                raise ValidationError("Una definicion por penales requiere ambos marcadores.")
            if self.home_penalties == self.away_penalties:
                raise ValidationError("Los penales deben determinar un ganador.")


class PlayoffMatch(models.Model):
    SINGLE = "single"
    FIRST = "first"
    SECOND = "second"
    REPLAY = "replay"
    LEG_CHOICES = [
        (SINGLE, "Partido unico"),
        (FIRST, "Ida"),
        (SECOND, "Vuelta"),
        (REPLAY, "Desempate"),
    ]

    tie = models.ForeignKey(PlayoffTie, on_delete=models.CASCADE, related_name="match_links")
    match = models.OneToOneField("matches.Match", on_delete=models.PROTECT, related_name="playoff_link")
    leg = models.CharField(max_length=10, choices=LEG_CHOICES, default=SINGLE)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["tie", "leg"], name="unique_playoff_tie_leg"),
        ]
        indexes = [
            models.Index(fields=["tie", "leg"]),
        ]

    def __str__(self):
        return f"{self.tie} - {self.get_leg_display()}"