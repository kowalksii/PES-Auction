from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.db import transaction
from django.db.models import Case, IntegerField, Value, When, Q

from django.http import HttpResponse

from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (SimpleDocTemplate, Table,TableStyle,Paragraph,Spacer,)


from .models import Participant, Player, Auction
from .forms import LoginForm, PlayerAuctionForm, ParticipantForm, PlayerForm, AuctionForm

def home(request):
    auction = Auction.objects.first()
    return render(request,"home.html",{"auction":auction})

def login_view(request):
    if request.user.is_authenticated:
        messages.info(request,"You are already logged in.")
        return redirect("home")
    if request.method =="POST":
        form = LoginForm(request, data = request.POST)

        if form.is_valid():
            username = form.cleaned_data["username"]
            password = form.cleaned_data["password"]

            user = authenticate(request, username=username, password=password, )
            if user is not None:
                login(request,user)
                messages.success(request,f"Welcome, {user.username}!")
                return redirect("home")
            messages.error(request," Invalid username or password.")

    else:
        form = LoginForm()
    return render(request,"login.html",{"form":form,},)

@login_required
def logout_view(request):
    try:
        logout(request)
        messages.success(request," You have been loggged out successfully.")

    except Exception:
        messages.error(request,"Something went wrong while logging out.")

    return redirect("home")


@login_required
def auction(request):
    search = request.GET.get("search", "").strip()

    participants = Participant.objects.order_by("name")

    players = Player.objects.select_related("owner")

    if search:
        players = players.filter(
            Q(name__icontains=search) |
            Q(owner__name__icontains=search)
        )

    players = (
        players
        .annotate(
            sold=Case(
                When(owner__isnull=True, then=Value(0)),
                default=Value(1),
                output_field=IntegerField(),
            )
        )
        .order_by("sold", "name")
    )

    if request.method == "POST":

        player = get_object_or_404(
            Player,
            pk=request.POST.get("player_id"),
        )

        form = PlayerAuctionForm(
            request.POST,
            instance=player,
        )

        try:
            with transaction.atomic():

                is_new_auction = player.owner is None

                if form.is_valid():

                    form.save()

                    if is_new_auction:
                        messages.success(
                            request,
                            f"{player.name} auction completed successfully."
                        )
                    else:
                        messages.success(
                            request,
                            f"{player.name} auction updated successfully."
                        )

                    return redirect("auction")

                messages.error(
                    request,
                    "Please correct the errors below."
                )

        except Exception:
            messages.error(
                request,
                "An unexpected error occurred while saving the auction."
            )

    else:
        player = None
        form = None

    # Build (player, form) pairs for the template
    player_forms = []

    for current_player in players:

        if (
            request.method == "POST"
            and player
            and current_player.id == player.id
        ):
            # Preserve validation errors for the submitted row
            current_form = form

        else:
            current_form = PlayerAuctionForm(
                instance=current_player
            )

        player_forms.append(
            (
                current_player,
                current_form,
            )
        )

    context = {
        "participants": participants,
        "player_forms": player_forms,
        "dashboard": True,
        "search": search,
    }

    return render(
        request,
        "auction.html",
        context,
    )

@login_required
def summary(request):

    search = request.GET.get("search", "").strip()

    participants = Participant.objects.all()

    if search:
        participants = participants.filter(
            name__icontains=search
        )

    participants = participants.order_by("name")

    context = {
        "participants": participants,
        "search": search,
        "dashboard": True,
    }

    return render(
        request,
        "summary.html",
        context,
    )

@login_required
def team_detail(request, participant_id):
    participant = get_object_or_404(
        Participant,
        pk=participant_id,
    )

    players = (
        participant.players
        .order_by("name")
    )

    total_spent = sum(
        player.price
        for player in players
    )
    total_players = players.count()

    context = {
        "participant": participant,
        "players": players,
        "total_spent": total_spent,
        "total_players": total_players,
        "dashboard": True,
    }

    return render(
        request,
        "team_detail.html",
        context,
    )

@login_required
def team_detail_pdf(request, participant_id):

    participant = get_object_or_404(
        Participant,
        pk=participant_id,
    )

    players = participant.players.order_by("name")

    total_spent = sum(player.price for player in players)

    total_players = players.count()

    filename = (
        f"{participant.name.replace(' ', '_')}_Team_Details.pdf"
    )

    response = HttpResponse(
        content_type="application/pdf"
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    document = SimpleDocTemplate(
        response,
        pagesize=(8.27 * inch, 11.69 * inch),
    )

    styles = getSampleStyleSheet()

    elements = []

    elements.append(
        Paragraph(
            "<b>PES Auction - Team Details</b>",
            styles["Title"],
        )
    )

    elements.append(Spacer(1, 0.30 * inch))

    elements.append(
        Paragraph(
            f"<b>Participant:</b> {participant.name}",
            styles["Normal"],
        )
    )

    elements.append(
        Paragraph(
            f"<b>Total Coins:</b> {participant.total_coins}",
            styles["Normal"],
        )
    )

    elements.append(
        Paragraph(
            f"<b>Remaining Coins:</b> {participant.remaining_coins}",
            styles["Normal"],
        )
    )

    elements.append(
        Paragraph(
            f"<b>Coins Spent:</b> {total_spent}",
            styles["Normal"],
        )
    )

    elements.append(
        Paragraph(
            f"<b>Total Players Purchased:</b> {total_players}",
            styles["Normal"],
        )
    )

    elements.append(Spacer(1, 0.30 * inch))

    data = [
        ["Player Name", "Purchase Price"]
    ]

    for player in players:
        data.append(
            [
                player.name,
                str(player.price),
            ]
        )

    table = Table(
        data,
        colWidths=[4.8 * inch, 1.6 * inch],
    )

    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.gray),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, -1), colors.lightgrey),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 10),
            ]
        )
    )

    elements.append(table)

    elements.append(Spacer(1, 0.30 * inch))

    elements.append(
        Paragraph(
            f"<b>Total Players:</b> {total_players}",
            styles["Heading3"],
        )
    )

    elements.append(
        Paragraph(
            f"<b>Total Coins Spent:</b> {total_spent}",
            styles["Heading3"],
        )
    )

    document.build(elements)

    return response


#--------------- PARTICIPANT ------------------------------

@login_required
def participants(request):

    search = request.GET.get("search", "").strip()

    participants = Participant.objects.all()

    if search:
        participants = participants.filter(
            name__icontains=search
        )

    participants = participants.order_by("name")

    context = {
        "participants": participants,
        "search": search,
        "dashboard": True,
    }

    return render(
        request,
        "participants.html",
        context,
    )

@login_required
def participant_create(request):

    if request.method == "POST":

        form = ParticipantForm(request.POST)

        try:

            with transaction.atomic():

                if form.is_valid():

                    participant = form.save(commit=False)
                    participant.auction = Auction.objects.first()
                    participant.save()

                    messages.success(
                        request,
                        f"{participant.name} added successfully."
                    )

                    return redirect("participants")

                messages.error(
                    request,
                    "Please correct the errors below."
                )

        except Exception:
            messages.error(
                request,
                "Unable to create participant."
            )

    else:
        form = ParticipantForm()

    context = {
        "form": form,
        "title": "Add Participant",
        "dashboard": True,
    }

    return render(
        request,
        "participant_form.html",
        context,
    )

@login_required
def participant_update(request, participant_id):

    participant = get_object_or_404(
        Participant,
        pk=participant_id,
    )

    if request.method == "POST":

        form = ParticipantForm(
            request.POST,
            instance=participant,
        )

        try:

            with transaction.atomic():

                if form.is_valid():

                    participant = form.save()

                    messages.success(
                        request,
                        f"{participant.name} updated successfully."
                    )

                    return redirect("participants")

                messages.error(
                    request,
                    "Please correct the errors below."
                )

        except Exception:
            messages.error(
                request,
                "Unable to update participant."
            )

    else:

        form = ParticipantForm(
            instance=participant,
        )

    context = {
        "form": form,
        "participant": participant,
        "title": "Edit Participant",
        "dashboard": True,
    }

    return render(
        request,
        "participant_form.html",
        context,
    )

@login_required
def participant_delete(request, participant_id):

    participant = get_object_or_404(
        Participant,
        pk=participant_id,
    )

    if request.method == "POST":

        if participant.players.exists():

            player_count = participant.players.count()

            messages.error(
                request,
                f'Cannot delete "{participant.name}" because they have already auctioned {player_count} player{"s" if player_count != 1 else ""}.'
            )

            return redirect("participants")

        try:

            with transaction.atomic():

                participant_name = participant.name

                participant.delete()

                messages.success(
                    request,
                    f"{participant_name} deleted successfully."
                )

        except Exception:

            messages.error(
                request,
                "Unable to delete participant."
            )

    return redirect("participants")

#--------------------------- PLAYER --------------------------------

@login_required
def players(request):

    search = request.GET.get("search", "").strip()

    players = Player.objects.select_related("owner")

    if search:
        players = players.filter(
            name__icontains=search
        )

    players = players.order_by("name")

    context = {
        "players": players,
        "search": search,
        "dashboard": True,
    }

    return render(
        request,
        "players.html",
        context,
    )

@login_required
def player_create(request):

    if request.method == "POST":

        form = PlayerForm(request.POST)

        try:

            with transaction.atomic():

                if form.is_valid():

                    player = form.save(commit=False)
                    player.auction = Auction.objects.first()
                    player.save()

                    messages.success(
                        request,
                        f"{player.name} added successfully."
                    )

                    return redirect("players")

                messages.error(
                    request,
                    "Please correct the errors below."
                )

        except Exception:
            messages.error(
                request,
                "Unable to create player."
            )

    else:

        form = PlayerForm()

    context = {
        "form": form,
        "title": "Add Player",
        "dashboard": True,
    }

    return render(
        request,
        "player_form.html",
        context,
    )

@login_required
def player_update(request, player_id):

    player = get_object_or_404(
        Player,
        pk=player_id,
    )

    if request.method == "POST":

        form = PlayerForm(
            request.POST,
            instance=player,
        )

        try:

            with transaction.atomic():

                if form.is_valid():

                    player = form.save()

                    messages.success(
                        request,
                        f"{player.name} updated successfully."
                    )

                    return redirect("players")

                messages.error(
                    request,
                    "Please correct the errors below."
                )

        except Exception:
            messages.error(
                request,
                "Unable to update player."
            )

    else:

        form = PlayerForm(
            instance=player,
        )

    context = {
        "form": form,
        "player": player,
        "title": "Edit Player",
        "dashboard": True,
    }

    return render(
        request,
        "player_form.html",
        context,
    )

@login_required
def player_delete(request, player_id):

    player = get_object_or_404(
        Player,
        pk=player_id,
    )

    if request.method == "POST":

        if player.owner is not None:

            messages.error(
                request,
                f'Cannot delete "{player.name}" because it has already been auctioned to {player.owner.name}.'
            )

            return redirect("players")

        try:

            with transaction.atomic():

                player_name = player.name

                player.delete()

                messages.success(
                    request,
                    f"{player_name} deleted successfully."
                )

        except Exception:

            messages.error(
                request,
                "Unable to delete player."
            )

    return redirect("players")


#----------------------------TOURNAMENT-------------------


@login_required
def tournament_create(request):

    if Auction.objects.exists():

        messages.warning(
            request,
            "A tournament already exists. Delete it before creating a new one."
        )

        return redirect("home")

    if request.method == "POST":

        form = AuctionForm(request.POST)

        if form.is_valid():

            try:

                with transaction.atomic():

                    form.save()

                    messages.success(
                        request,
                        "Tournament created successfully."
                    )

                    return redirect("home")

            except Exception:

                messages.error(
                    request,
                    "Unable to create tournament."
                )

    else:

        form = AuctionForm()

    return render(
        request,
        "auction_form.html",
        {
            "form": form,
            "title": "Create Tournament",
        },
    )

@login_required
def tournament_view(request):

    if not Auction.objects.exists():

        messages.error(
            request,
            "No tournament found."
        )

        return redirect("home")

    return redirect("auction")

@login_required
def tournament_delete(request):

    if request.method != "POST":
        return redirect("home")

    tournament = Auction.objects.first()

    if tournament is None:

        messages.error(
            request,
            "No tournament found."
        )

        return redirect("home")

    try:

        with transaction.atomic():

            tournament_name = tournament.name

            # Delete the tournament
            tournament.delete()

            messages.success(
                request,
                f'"{tournament_name}" has been deleted successfully.'
            )

    except Exception:

        messages.error(
            request,
            "Unable to delete the tournament."
        )

    return redirect("home")