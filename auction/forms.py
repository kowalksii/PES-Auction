from django import forms
from django.core.exceptions import ValidationError
from django.contrib.auth.forms import AuthenticationForm

from .models import Participant, Player, Auction

class AuctionForm(forms.ModelForm):
    class Meta:
        model = Auction
        fields = ["name"]
        widgets = {
            "name":forms.TextInput(
                attrs={
                    "class":"form-control",
                    "placeholder":"Auction Name",
                }
            )
        }

class ParticipantForm(forms.ModelForm):
    class Meta:
        model = Participant
        fields = ["name", "total_coins"]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Participant Name",
                }
            ),
            "total_coins": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 1,
                    "placeholder": "Total Coins",
                }
            ),
        }

    def clean_total_coins(self):
        total_coins = self.cleaned_data["total_coins"]
    
        if total_coins < 0:
            raise ValidationError(
                "Total coins cannot be negative."
            )
    
        if self.instance.pk:
            spent = sum(
                player.price
                for player in self.instance.players.all()
            )
    
            if total_coins < spent:
                raise ValidationError(
                    f"Total coins cannot be less than the "
                    f"already spent amount ({spent})."
                )
    
        return total_coins


class PlayerForm(forms.ModelForm):
    class Meta:
        model = Player
        fields = ["name"]

        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "Player Name",
                }
            ),
        }


class PlayerAuctionForm(forms.ModelForm):
    class Meta:
        model = Player
        fields = ["owner", "price"]

        widgets = {
            "owner": forms.Select(
                attrs={
                    "class": "form-select",
                }
            ),
            "price": forms.NumberInput(
                attrs={
                    "class": "form-control",
                    "min": 0,
                    "placeholder": "Purchase Price",
                }
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        owner = cleaned_data.get("owner")
        price = cleaned_data.get("price")

        if owner is None:
            if price != 0:
                raise ValidationError(
                    "Price must be 0 when no Participant is selected."
                )
            return cleaned_data

        if price < 0:
            raise ValidationError("Purchase price must be equal to or greater than zero.")

        # Available coins (calculated property)
        available = owner.remaining_coins

        # If editing and keeping the same owner,
        # refund the previous price before validation.
        if (
            self.instance.pk
            and self.instance.owner
            and self.instance.owner == owner
        ):
            available += self.instance.price

        if price > available:
            raise ValidationError(
                f"{owner.name} has only {available} coins remaining."
            )

        return cleaned_data


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Username",
                "autofocus": True,
            }
        )
    )

    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "placeholder": "Password",
            }
        )
    )