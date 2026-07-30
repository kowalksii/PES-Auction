from django.urls import path
from .import views

urlpatterns = [
    path("", views.home, name='home'),
    path("login/", views.login_view, name = "login"),
    path("logout/", views.logout_view, name="logout"),
    path("auction/",views.auction, name="auction"),
    path("summary/", views.summary, name="summary"),
    path("team/<int:participant_id>/", views.team_detail, name="team_detail"),
    path("team/<int:participant_id>/pdf/",views.team_detail_pdf, name="team_detail_pdf"),

    path("participants/",views.participants, name="participants"),
    path("participant/add/", views.participant_create, name="participant_create"),
    path("participant/<int:participant_id>/edit/",views.participant_update, name="participant_update"),
    path("participant/<int:participant_id>/delete/",views.participant_delete, name="participant_delete"),

    path("players/",views.players, name="players"),
    path("player/add/", views.player_create, name="player_create"),
    path("player/<int:player_id>/edit/", views.player_update,name="player_update"),
    path("player/<int:player_id>/delete/", views.player_delete, name="player_delete"),

    path("tournament/create/", views.tournament_create, name="tournament_create"),
    path("tournament/", views.tournament_view, name="tournament_view"),
    path("tournament/delete/", views.tournament_delete, name="tournament_delete"),

]