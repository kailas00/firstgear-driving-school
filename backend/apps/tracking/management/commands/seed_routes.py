from django.core.management.base import BaseCommand

from apps.tracking.models import PickupRoute, PickupStop

DEMO_ROUTES = [
    {
        "name": "Kothrud – Deccan Loop (Demo)",
        "shift": PickupRoute.Shift.MORNING,
        "stops": [
            ("Kothrud Depot", 18.5074, 73.8077, 0),
            ("Karve Statue", 18.5018, 73.8219, 10),
            ("Nal Stop", 18.5071, 73.8312, 18),
            ("Deccan Gymkhana", 18.5167, 73.8412, 26),
        ],
    },
    {
        "name": "Baner – Aundh Express (Demo)",
        "shift": PickupRoute.Shift.EVENING,
        "stops": [
            ("Baner High Street", 18.5590, 73.7868, 0),
            ("Balewadi Phata", 18.5632, 73.7921, 8),
            ("Aundh Parihar Chowk", 18.5580, 73.8075, 16),
            ("University Circle", 18.5401, 73.8290, 26),
        ],
    },
]


class Command(BaseCommand):
    help = "Idempotently seed two Pune demo pickup routes with stops."

    def handle(self, *args, **options):
        created_routes = 0
        for data in DEMO_ROUTES:
            path = [[lat, lng] for _, lat, lng, _ in data["stops"]]
            route, created = PickupRoute.objects.get_or_create(
                name=data["name"],
                defaults={"shift": data["shift"], "path": path, "active": True},
            )
            if created:
                created_routes += 1
            for order, (name, lat, lng, mins) in enumerate(data["stops"]):
                PickupStop.objects.get_or_create(
                    route=route,
                    name=name,
                    defaults={
                        "lat": lat,
                        "lng": lng,
                        "order": order,
                        "minutes_from_start": mins,
                        "active": True,
                    },
                )
        self.stdout.write(self.style.SUCCESS(f"Seeded {created_routes} new route(s)."))
