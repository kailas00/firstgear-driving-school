from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class Vehicle(BaseModel):
    class VehicleType(models.TextChoices):
        CAR = "CAR", "Car"
        SCOOTER = "SCOOTER", "Scooter"

    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        IN_SERVICE = "IN_SERVICE", "In Service"
        BROKEN_DOWN = "BROKEN_DOWN", "Broken Down"
        RETIRED = "RETIRED", "Retired"

    class FuelType(models.TextChoices):
        PETROL = "PETROL", "Petrol"
        DIESEL = "DIESEL", "Diesel"
        CNG = "CNG", "CNG"

    name = models.CharField(max_length=50, unique=True)
    registration_number = models.CharField(max_length=20, unique=True)
    vehicle_type = models.CharField(max_length=20, choices=VehicleType.choices)
    make_model = models.CharField(max_length=100)
    fuel_type = models.CharField(max_length=10, choices=FuelType.choices, default=FuelType.PETROL)
    # Real km per litre (km per kg for CNG). Empty = guess from make_model (see fuel.py).
    mileage_kmpl = models.DecimalField(max_digits=5, decimal_places=1, null=True, blank=True)
    is_dual_control = models.BooleanField(default=False)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    odometer_km = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.registration_number})"


class VehicleDocument(BaseModel):
    class DocType(models.TextChoices):
        RC = "RC", "RC"
        INSURANCE = "INSURANCE", "Insurance"
        PUC = "PUC", "PUC"
        PERMIT = "PERMIT", "Permit"
        FITNESS = "FITNESS", "Fitness"

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    doc_type = models.CharField(max_length=20, choices=DocType.choices)
    number = models.CharField(max_length=64)
    valid_until = models.DateField()

    class Meta:
        ordering = ["valid_until", "vehicle__name"]

    def __str__(self):
        return f"{self.vehicle.name} - {self.doc_type} ({self.number})"


class ServiceRecord(BaseModel):
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="service_records",
    )
    serviced_on = models.DateField()
    odometer_km = models.PositiveIntegerField()
    description = models.TextField()
    cost_paise = models.PositiveIntegerField()
    next_due_on = models.DateField(null=True, blank=True)
    next_due_km = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-serviced_on", "-created_at"]

    def __str__(self):
        return f"{self.vehicle.name} service on {self.serviced_on}"


class FuelLog(BaseModel):
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="fuel_logs",
    )
    filled_on = models.DateField()
    litres = models.DecimalField(max_digits=6, decimal_places=2)
    cost_paise = models.PositiveIntegerField()
    filled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="fuel_logs",
    )

    class Meta:
        ordering = ["-filled_on", "-created_at"]

    def __str__(self):
        return f"{self.vehicle.name} - {self.litres}L on {self.filled_on}"


class Breakdown(BaseModel):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        RESOLVED = "RESOLVED", "Resolved"

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="breakdowns",
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="reported_breakdowns",
    )
    reported_at = models.DateTimeField(default=timezone.now)
    description = models.TextField()
    latitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    longitude = models.DecimalField(
        max_digits=9,
        decimal_places=6,
        null=True,
        blank=True,
    )
    photo_path = models.CharField(max_length=255, blank=True)
    media_type = models.CharField(max_length=20, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    assigned_mechanic = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_breakdowns",
        limit_choices_to={"role": "MECHANIC"},
    )

    class Meta:
        ordering = ["-reported_at"]

    def __str__(self):
        return f"{self.vehicle.name} breakdown ({self.status})"


class TrafficFine(BaseModel):
    # TODO(core): trace driver from lesson
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="traffic_fines",
    )
    occurred_at = models.DateTimeField()
    challan_number = models.CharField(max_length=64, unique=True)
    amount_paise = models.PositiveIntegerField()
    driver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="traffic_fines",
    )
    learner = models.ForeignKey(
        "learners.Learner",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="traffic_fines",
    )

    class Meta:
        ordering = ["-occurred_at"]

    def __str__(self):
        return f"{self.challan_number} - {self.vehicle.name}"


class MechanicContact(BaseModel):
    """External mechanic directory — staff schedule maintenance, instructors call during breakdowns."""

    name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    specialty = models.CharField(max_length=100, blank=True)
    workshop = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.phone})"
