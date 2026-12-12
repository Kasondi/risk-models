from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Member(models.Model):
    """One person in the pension scheme."""

    class Sex(models.TextChoices):
        MALE = "M", "Male"
        FEMALE = "F", "Female"

    name = models.CharField(max_length=100)
    sex = models.CharField(max_length=1, choices=Sex.choices, default=Sex.MALE)
    age = models.PositiveIntegerField(validators=[MinValueValidator(20), MaxValueValidator(110)])
    salary = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(0)])
    service = models.DecimalField(
        "years of service", max_digits=5, decimal_places=2, validators=[MinValueValidator(0)]
    )
    retirement_age = models.PositiveIntegerField(
        default=65, validators=[MinValueValidator(50), MaxValueValidator(75)]
    )

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name
