from datetime import time
from django import forms
from django.utils import timezone
from .models import Building, Room, VacancyReport

OVERLAP_MSG = "You already have a report for this room during an overlapping time slot."


class SearchForm(forms.Form):
    building = forms.ModelChoiceField(
        queryset=Building.objects.filter(is_active=True),
        required=False,
        empty_label="All buildings",
    )
    floor = forms.IntegerField(
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={"placeholder": "Any floor"}),
    )
    room_type = forms.ChoiceField(
        choices=[("", "Any type")] + list(VacancyReport.RoomType.choices),
        required=False,
    )
    date = forms.DateField(
        required=False,
        widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    )
    time = forms.TimeField(
        required=False,
        widget=forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
    )


class RoomSelect(forms.Select):
    def create_option(self, name, value, label, selected, index, subindex=None, attrs=None):
        option = super().create_option(name, value, label, selected, index, subindex=subindex, attrs=attrs)
        if hasattr(value, "instance") and value.instance is not None:
            option["attrs"]["data-building-id"] = str(value.instance.building_id)
            option["attrs"]["data-floor"] = str(value.instance.floor)
        return option


class ReportForm(forms.ModelForm):
    building = forms.ModelChoiceField(
        queryset=Building.objects.filter(is_active=True).order_by("name"),
        required=False,
        empty_label="Select a building...",
    )
    floor = forms.ChoiceField(
        choices=[("", "Select a floor...")],
        required=False,
    )
    date_mode = forms.ChoiceField(
        label="Date",
        choices=[("auto", "Today (automatic)"), ("manual", "Choose a date")],
        widget=forms.RadioSelect,
        initial="auto",
    )

    field_order = ["building", "floor", "room", "room_type", "is_vacant", "date_mode", "date",
                   "slot_start", "slot_end", "notes"]

    class Meta:
        model = VacancyReport
        fields = ("room", "room_type", "is_vacant", "date", "slot_start", "slot_end", "notes")
        labels = {
            "room_type": "Room type",
            "is_vacant": "Room is vacant",
            "date": "Pick a date",
            "slot_start": "From",
            "slot_end": "Until",
        }
        help_texts = {"date": "Only used if you chose “Choose a date”."}
        widgets = {
            "room": RoomSelect(),
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "slot_start": forms.TimeInput(format="%H:%M", attrs={"type": "time", "min": "08:00", "max": "19:00"}),
            "slot_end": forms.TimeInput(format="%H:%M", attrs={"type": "time", "min": "08:00", "max": "19:00"}),
            "notes": forms.TextInput(attrs={"placeholder": "Optional — e.g. AC working, quiet, power outlets available"}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        self.fields["date"].required = False
        rooms = Room.objects.filter(
            building__is_active=True, is_accessible=True
        ).select_related("building")
        self.fields["room"].queryset = rooms
        self.fields["room"].empty_label = "Select a room..."
        floors = sorted(set(rooms.values_list("floor", flat=True)))
        self.fields["floor"].choices = [("", "Select a floor...")] + [
            (str(f), f"Floor {f}") for f in floors
        ]
        if self.instance.pk:
            self.initial["date_mode"] = "manual"
            self.initial["building"] = self.instance.room.building_id
            self.initial["floor"] = str(self.instance.room.floor)

    def clean(self):
        data = super().clean()
        building = data.get("building")
        floor = data.get("floor")
        room = data.get("room")
        if building and room and room.building_id != building.pk:
            self.add_error("room", "Selected room does not belong to the chosen building.")
        if floor and room and str(room.floor) != str(floor):
            self.add_error("room", "Selected room is not on the chosen floor.")

        mode = data.get("date_mode")
        if mode == "auto":
            data["date"] = timezone.localdate()
        elif mode == "manual":
            day = data.get("date")
            if not day:
                self.add_error("date", "Pick a date, or choose “Today (automatic)”.")
            elif day < timezone.localdate():
                self.add_error("date", "The date can't be in the past.")

        start, end = data.get("slot_start"), data.get("slot_end")
        if start and end:
            if start >= end:
                raise forms.ValidationError("Start time must be before end time.")
            if start < time(8, 0) or end > time(19, 0):
                raise forms.ValidationError("Times must be between 8:00 AM and 7:00 PM.")

            room = data.get("room")
            day = data.get("date")
            if self.user and room and day:
                overlaps = VacancyReport.overlapping_reports(
                    reporter=self.user,
                    room=room,
                    date=day,
                    slot_start=start,
                    slot_end=end,
                    exclude_pk=self.instance.pk,
                )
                if overlaps.exists():
                    raise forms.ValidationError(OVERLAP_MSG)
        return data

    def _post_clean(self):
        if self.errors:
            return
        super()._post_clean()