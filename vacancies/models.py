from datetime import time
from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.utils import timezone

class Building(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    def __str__(self):
        return self.name

class Room(models.Model):
    building = models.ForeignKey(Building, on_delete=models.PROTECT, related_name="rooms")
    floor = models.PositiveSmallIntegerField(validators=[MaxValueValidator(50)])
    name = models.CharField(max_length=50)
    is_accessible = models.BooleanField(default=True)

    class Meta:
        unique_together = ("building", "name")
        ordering = ["building__name", "floor", "name"]

    def __str__(self):
        return f"{self.building.name} {self.name}"

class VacancyReport(models.Model):
    class RoomType(models.TextChoices):
        AIRCON = "aircon", "Air-conditioned"
        OPEN = "open", "Open-windowed"

    room = models.ForeignKey(Room, on_delete=models.PROTECT, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                 related_name="vacancy_reports")
    room_type = models.CharField(max_length=10, choices=RoomType.choices, default=RoomType.AIRCON)
    is_vacant = models.BooleanField(default=True)
    date = models.DateField(default=timezone.localdate)
    slot_start = models.TimeField()
    slot_end = models.TimeField()
    notes = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["date", "room"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(slot_start__lt=models.F("slot_end")),
                name="vacancy_slot_start_before_end",
            ),
            models.CheckConstraint(
                condition=models.Q(slot_start__gte=time(8, 0), slot_end__lte=time(19, 0)),
                name="vacancy_within_school_hours",
            ),
        ]

    @classmethod
    def overlapping_reports(cls, reporter, room, date, slot_start, slot_end, exclude_pk=None):
        qs = cls.objects.filter(
            reporter=reporter,
            room=room,
            date=date,
            slot_start__lt=slot_end,
            slot_end__gt=slot_start,
        )
        if exclude_pk is not None:
            qs = qs.exclude(pk=exclude_pk)
        return qs

    def __str__(self):
        return f"{self.room} ({'vacant' if self.is_vacant else 'occupied'})"