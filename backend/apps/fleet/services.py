from datetime import date

from django.utils import timezone

from apps.lessons.models import Lesson

from .models import ServiceRecord, Vehicle, VehicleDocument

MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_VIDEO_BYTES = 20 * 1024 * 1024


def detect_breakdown_media(data: bytes) -> tuple[str, str, int] | None:
    """Return (media_type, extension, max_bytes) strictly from magic bytes."""
    if data.startswith(b"\xff\xd8\xff"):
        return ("IMAGE", ".jpg", MAX_IMAGE_BYTES)
    if data.startswith(b"\x89PNG"):
        return ("IMAGE", ".png", MAX_IMAGE_BYTES)
    if len(data) >= 8 and data[4:8] == b"ftyp":
        return ("VIDEO", ".mp4", MAX_VIDEO_BYTES)
    return None


def trace_fine_driver(vehicle: Vehicle, occurred_at):
    lesson = (
        Lesson.objects.filter(
            vehicle=vehicle,
            start__lte=occurred_at,
            end__gt=occurred_at,
        )
        .select_related("instructor", "learner__user")
        .first()
    )
    if lesson is None:
        return None, None, "No lesson at that time"
    instructor_name = lesson.instructor.get_full_name() or lesson.instructor.username
    if lesson.learner is not None:
        learner_name = lesson.learner.user.get_full_name() or lesson.learner.user.username
    else:
        learner_name = "Trial learner"
    return (
        lesson.instructor,
        lesson.learner,
        f"Driver at the time: {instructor_name} with learner {learner_name}",
    )


def fleet_alerts(today: date | None = None) -> list[dict]:
    if today is None:
        today = timezone.localdate()

    alerts: list[dict] = []
    for doc in VehicleDocument.objects.select_related("vehicle").all():
        days_left = (doc.valid_until - today).days
        if days_left <= 30:
            label = "overdue" if days_left < 0 else f"due in {days_left} days"
            alerts.append(
                {
                    "kind": "DOCUMENT",
                    "vehicle_id": str(doc.vehicle_id),
                    "vehicle_name": doc.vehicle.name,
                    "title": f"{doc.doc_type} ({doc.number})",
                    "due_on": doc.valid_until.isoformat(),
                    "days_left": days_left,
                    "status": "overdue" if days_left < 0 else label,
                }
            )

    seen_vehicles: set = set()
    for rec in ServiceRecord.objects.select_related("vehicle").order_by(
        "vehicle_id", "-serviced_on", "-created_at"
    ):
        if rec.vehicle_id in seen_vehicles:
            continue
        seen_vehicles.add(rec.vehicle_id)
        if rec.next_due_on is not None:
            days_left = (rec.next_due_on - today).days
            if days_left <= 30:
                label = "overdue" if days_left < 0 else f"due in {days_left} days"
                alerts.append(
                    {
                        "kind": "SERVICE_DATE",
                        "vehicle_id": str(rec.vehicle_id),
                        "vehicle_name": rec.vehicle.name,
                        "title": "Scheduled service",
                        "due_on": rec.next_due_on.isoformat(),
                        "days_left": days_left,
                        "status": "overdue" if days_left < 0 else label,
                    }
                )
        if rec.next_due_km is not None:
            km_left = rec.next_due_km - rec.vehicle.odometer_km
            if km_left <= 500:
                alerts.append(
                    {
                        "kind": "SERVICE_KM",
                        "vehicle_id": str(rec.vehicle_id),
                        "vehicle_name": rec.vehicle.name,
                        "title": f"Service at {rec.next_due_km} km",
                        "due_on": None,
                        "days_left": None,
                        "status": "overdue" if km_left <= 0 else f"due in {km_left} km",
                    }
                )

    alerts.sort(key=lambda a: (a["days_left"] is None, a["days_left"] or 0, a["vehicle_name"]))
    return alerts
