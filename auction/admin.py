from django.contrib import admin

from .models import Participant, Player, Auction


@admin.register(Participant)
class ParticipantAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "total_coins",
        "remaining_coins",
    )

    search_fields = (
        "name",
    )

    ordering = (
        "name",
    )


@admin.register(Player)
class PlayerAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "owner",
        "price",
    )

    list_filter = (
        "owner",
    )

    search_fields = (
        "name",
    )

    autocomplete_fields = (
        "owner",
    )

    ordering = (
        "name",
    )

admin.site.register(Auction)