from django.conf import settings
from django.contrib.postgres.fields import ArrayField
from django.db import models
from django.db.models import Q

from apps.core.models import BaseModel


class Contact(BaseModel):
    class Language(models.TextChoices):
        EN = "EN", "English"
        HI = "HI", "Hindi"
        MR = "MR", "Marathi"

    phone = models.CharField(
        max_length=16,
        unique=True,
        help_text="E.164, e.g. +919876543210",
    )
    name = models.CharField(max_length=150)
    email = models.EmailField(blank=True)
    consent_at = models.DateTimeField(null=True, blank=True)
    consent_version = models.CharField(max_length=32, blank=True)
    preferred_language = models.CharField(
        max_length=8,
        choices=Language.choices,
        default=Language.EN,
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.phone})"


class Enquiry(BaseModel):
    class ForWhom(models.TextChoices):
        SELF = "SELF", "Self"
        CHILD = "CHILD", "Child"

    class Source(models.TextChoices):
        CALL = "CALL", "Call"
        MISSED_CALL = "MISSED_CALL", "Missed Call"
        WALK_IN = "WALK_IN", "Walk-in"
        WHATSAPP = "WHATSAPP", "WhatsApp"
        WEBSITE = "WEBSITE", "Website"
        GOOGLE = "GOOGLE", "Google"
        REFERRAL = "REFERRAL", "Referral"

    class Tag(models.TextChoices):
        FIRST_TIMER = "FIRST_TIMER", "First-timer"
        NERVOUS = "NERVOUS", "Nervous"
        FEMALE_INSTRUCTOR = "FEMALE_INSTRUCTOR", "Female instructor"
        EARLY_MORNING = "EARLY_MORNING", "Early morning"
        WEEKEND_ONLY = "WEEKEND_ONLY", "Weekend only"
        LICENCE_HOLDER = "LICENCE_HOLDER", "Licence holder"
        NEEDS_PICKUP = "NEEDS_PICKUP", "Needs pickup"
        AGE_PENDING = "AGE_PENDING", "Age pending"

    class Status(models.TextChoices):
        NEW = "NEW", "New"
        CONTACTED = "CONTACTED", "Contacted"
        TRIAL_REQUESTED = "TRIAL_REQUESTED", "Trial Requested"
        TRIAL_BOOKED = "TRIAL_BOOKED", "Trial Booked"
        TRIAL_DONE = "TRIAL_DONE", "Trial Done"
        ENROLLED = "ENROLLED", "Enrolled"
        LOST = "LOST", "Lost"

    class LostReason(models.TextChoices):
        PRICE = "PRICE", "Price"
        TIMING = "TIMING", "Timing"
        DISTANCE = "DISTANCE", "Distance"
        OTHER_SCHOOL = "OTHER_SCHOOL", "Chose another school"
        NOT_ELIGIBLE = "NOT_ELIGIBLE", "Not eligible"
        NO_RESPONSE = "NO_RESPONSE", "No response"
        OTHER = "OTHER", "Other"

    contact = models.ForeignKey(
        Contact,
        on_delete=models.CASCADE,
        related_name="enquiries",
    )
    for_whom = models.CharField(
        max_length=10,
        choices=ForWhom.choices,
        default=ForWhom.SELF,
    )
    learner_name = models.CharField(max_length=150, blank=True)
    learner_date_of_birth = models.DateField(null=True, blank=True)
    source = models.CharField(max_length=20, choices=Source.choices)
    source_detail = models.CharField(max_length=120, blank=True)
    course_interest = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="enquiries",
    )
    has_learner_licence = models.BooleanField(default=False)
    preferred_time = models.CharField(max_length=100, blank=True)
    pickup_address = models.TextField(blank=True)
    tags = ArrayField(
        models.CharField(max_length=32, choices=Tag.choices),
        default=list,
        blank=True,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.NEW,
    )
    lost_reason = models.CharField(
        max_length=20,
        choices=LostReason.choices,
        blank=True,
    )
    lost_note = models.TextField(blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_enquiries",
    )
    first_contacted_at = models.DateTimeField(null=True, blank=True)
    converted_learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="converted_enquiries",
    )
    notes = models.TextField(blank=True)

    OPEN_STATUSES = (
        Status.NEW,
        Status.CONTACTED,
        Status.TRIAL_REQUESTED,
        Status.TRIAL_BOOKED,
        Status.TRIAL_DONE,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    @property
    def name(self) -> str:
        return self.contact.name

    @property
    def phone(self) -> str:
        return self.contact.phone

    def __str__(self):
        return f"{self.contact.name} ({self.contact.phone}) - {self.status}"


class Activity(BaseModel):
    class Kind(models.TextChoices):
        CALL_OUT = "CALL_OUT", "Outgoing Call"
        CALL_IN = "CALL_IN", "Incoming Call"
        MISSED_CALL = "MISSED_CALL", "Missed Call"
        WHATSAPP_IN = "WHATSAPP_IN", "WhatsApp In"
        WHATSAPP_OUT = "WHATSAPP_OUT", "WhatsApp Out"
        VISIT = "VISIT", "Visit"
        NOTE = "NOTE", "Note"
        STATUS_CHANGE = "STATUS_CHANGE", "Status Change"
        ASSIGNMENT = "ASSIGNMENT", "Assignment"
        TRIAL_EVENT = "TRIAL_EVENT", "Trial Event"

    enquiry = models.ForeignKey(
        Enquiry,
        on_delete=models.CASCADE,
        related_name="activities",
    )
    kind = models.CharField(max_length=20, choices=Kind.choices)
    summary = models.TextField()
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="crm_activities",
    )
    external_id = models.CharField(
        max_length=128,
        null=True,
        blank=True,
        unique=True,
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "activities"

    def __str__(self):
        return f"{self.kind}: {self.summary[:50]}"


class StaffDuty(BaseModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="crm_duty",
    )
    on_duty_date = models.DateField(null=True, blank=True)
    last_assigned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["user__username"]
        verbose_name_plural = "staff duties"

    def __str__(self):
        return f"{self.user.username} ({self.on_duty_date or 'off'})"


class FollowUp(BaseModel):
    enquiry = models.ForeignKey(
        Enquiry,
        on_delete=models.CASCADE,
        related_name="followups",
    )
    due_at = models.DateTimeField()
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="crm_followups",
    )
    note = models.TextField(blank=True)
    done_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_crm_followups",
    )

    class Meta:
        ordering = ["due_at", "created_at"]

    def __str__(self):
        status = "done" if self.done_at else "open"
        return f"FollowUp({self.enquiry.contact.name}, {status})"


class TrialWindow(BaseModel):
    class VehicleType(models.TextChoices):
        CAR = "CAR", "Car"
        SCOOTER = "SCOOTER", "Scooter"

    weekday = models.SmallIntegerField(
        null=True,
        blank=True,
        help_text="0=Monday .. 6=Sunday",
    )
    date = models.DateField(null=True, blank=True)
    start_time = models.TimeField()
    vehicle_type = models.CharField(max_length=20, choices=VehicleType.choices)
    capacity = models.PositiveSmallIntegerField(default=1)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["vehicle_type", "weekday", "date", "start_time"]
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(weekday__isnull=False) & Q(date__isnull=True))
                    | (Q(weekday__isnull=True) & Q(date__isnull=False))
                ),
                name="trial_window_weekday_xor_date",
            ),
            models.CheckConstraint(
                condition=Q(weekday__isnull=True)
                | (Q(weekday__gte=0) & Q(weekday__lte=6)),
                name="trial_window_weekday_0_to_6",
            ),
        ]

    def __str__(self):
        when = str(self.date) if self.date else f"Weekday {self.weekday}"
        return f"{self.vehicle_type} {when} {self.start_time:%H:%M} (cap {self.capacity})"


class TrialRequest(BaseModel):
    class Status(models.TextChoices):
        REQUESTED = "REQUESTED", "Requested"
        CONFIRMED = "CONFIRMED", "Confirmed"
        DECLINED = "DECLINED", "Declined"
        CANCELLED = "CANCELLED", "Cancelled"

    enquiry = models.ForeignKey(
        Enquiry,
        on_delete=models.CASCADE,
        related_name="trial_requests",
    )
    window = models.ForeignKey(
        TrialWindow,
        on_delete=models.PROTECT,
        related_name="requests",
    )
    date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.REQUESTED,
    )
    confirmed_lesson = models.OneToOneField(
        "lessons.Lesson",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="trial_request",
    )
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="confirmed_trial_requests",
    )
    decline_reason = models.TextField(blank=True)

    class Meta:
        ordering = ["date", "window__start_time", "-created_at"]

    def __str__(self):
        return f"TrialRequest({self.enquiry.contact.name}, {self.date}, {self.status})"
