from django.contrib import admin

from apps.playoffs.models import LeagueSettings, Playoff, PlayoffMatch, PlayoffTie


@admin.register(LeagueSettings)
class LeagueSettingsAdmin(admin.ModelAdmin):
    list_display = (
        "tournament",
        "category",
        "playoff_format",
        "direct_qualified",
        "repechage_teams",
        "teams_classified",
        "playoffs_enabled",
    )
    list_filter = ("category", "playoff_format", "playoffs_enabled")
    fieldsets = (
        (
            "Básico",
            {
                "fields": ("tournament", "category", "playoff_format"),
            },
        ),
        (
            "Configuración de equipos",
            {
                "fields": ("direct_qualified", "repechage_teams", "teams_classified"),
                "description": "Configurar según el formato seleccionado",
            },
        ),
        (
            "Reglas de juego",
            {
                "fields": (
                    "playoffs_enabled",
                    "playoffs_home_and_away",
                    "final_home_and_away",
                    "third_place_match",
                    "penalties_on_aggregate_tie",
                    "sporting_advantage_on_tie",
                    "replay_on_aggregate_tie",
                ),
            },
        ),
    )


class PlayoffTieInline(admin.TabularInline):
    model = PlayoffTie
    extra = 0
    fields = ("round", "position", "home_team", "away_team", "next_tie", "next_slot", "winner", "loser")
    readonly_fields = ("winner", "loser")


@admin.register(Playoff)
class PlayoffAdmin(admin.ModelAdmin):
    list_display = ("tournament", "category", "phase", "settings", "is_active", "created_at")
    list_filter = ("tournament", "category", "phase", "is_active")
    fieldsets = (
        (
            "Información",
            {
                "fields": ("tournament", "category", "phase", "settings", "parent_playoff", "is_active"),
            },
        ),
    )
    readonly_fields = ("created_at",)
    inlines = [PlayoffTieInline]


@admin.register(PlayoffTie)
class PlayoffTieAdmin(admin.ModelAdmin):
    list_display = ("playoff", "round", "position", "home_team", "away_team", "winner", "decided_by_penalties")
    list_filter = ("round", "decided_by_penalties")
    search_fields = ("home_team__name", "away_team__name")


@admin.register(PlayoffMatch)
class PlayoffMatchAdmin(admin.ModelAdmin):
    list_display = ("tie", "match", "leg")
    list_filter = ("leg",)