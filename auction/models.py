from django.db import models
from django.core.exceptions import ValidationError

# Create your models here.
class Auction(models.Model):
    name = models.CharField(max_length=100,unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class Participant(models.Model):
    name = models.CharField(max_length=100)
    auction = models.ForeignKey(Auction, on_delete=models.CASCADE, related_name="participants")
    total_coins = models.PositiveIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ["auction", "name"],
                name="unique_participant_per_auction",
            )
        ]
    
    @property
    def remaining_coins(self):
        spent = self.players.aggregate(
            total = models.Sum("price")
        )["total"] or 0
        return self.total_coins - spent

    def __str__(self):
        return self.name

class Player(models.Model):
    name = models.CharField(max_length=100)
    auction = models.ForeignKey(Auction, on_delete=models.CASCADE, related_name="players")
    owner = models.ForeignKey(Participant, on_delete=models.SET_NULL, null=True, blank=True, related_name='players')
    price = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['name']

        constraints = [
            models.UniqueConstraint(
                fields=["auction","name"],
                name="unique_player_per_auction",
            )
        ]

    def clean(self):
        if self.owner is None and self.price >0:
            raise ValidationError("Price cannot be entered without selecting an owner.")

    def __str__(self):
        if self.owner:
            return f"{self.name} -> {self.owner.name} "
        return self.name