import math
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import User
from apps.core.permissions import HasRole, IsStaffOrOwner
from apps.learners.access import notifiable_parents
from apps.learners.models import Learner
from apps.lessons.models import Lesson
from apps.notifications.senders import notify_users

from .models import LocationPing, PickupRoute, PickupStop
from .routes import compute_route_path, road_route

ON_MY_WAY_WINDOW_BEFORE = timedelta(minutes=30)


class StopInputSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    lat = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-90"), max_value=Decimal("90")
    )
    lng = serializers.DecimalField(
        max_digits=9, decimal_places=6, min_value=Decimal("-180"), max_value=Decimal("180")
    )
    order = serializers.IntegerField(min_value=0, default=0)
    minutes_from_start = serializers.IntegerField(min_value=0, default=0)
    active = serializers.BooleanField(default=True)


def _serialize_route(route: PickupRoute) -> dict:
    return {
        "id": str(route.id),
        "name": route.name,
        "shift": route.shift,
        "path": route.path,
        "active": route.active,
        "stops": [
            {
                "id": str(s.id),
                "name": s.name,
                "lat": float(s.lat),
                "lng": float(s.lng),
                "order": s.order,
                "minutes_from_start": s.minutes_from_start,
                "active": s.active,
            }
            for s in route.stops.filter(active=True).order_by("order")
        ],
    }


class PickupRouteListCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        routes = PickupRoute.objects.filter(active=True).prefetch_related("stops")
        return Response([_serialize_route(r) for r in routes])

    def post(self, request):
        if request.user.role not in (User.Role.OWNER, User.Role.STAFF):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        name = str(request.data.get("name") or "").strip()
        shift = str(request.data.get("shift") or PickupRoute.Shift.MORNING).upper()
        stops_data = request.data.get("stops") or []
        if not name or shift not in PickupRoute.Shift.values:
            return Response({"detail": "name and valid shift are required."}, status=status.HTTP_400_BAD_REQUEST)
        stop_ser = StopInputSerializer(data=stops_data, many=True)
        stop_ser.is_valid(raise_exception=True)
        validated_stops = stop_ser.validated_data
        path = request.data.get("path")
        if not path and validated_stops:
            coords = [(float(s["lat"]), float(s["lng"])) for s in sorted(validated_stops, key=lambda x: x["order"])]
            path = compute_route_path(coords)

        with transaction.atomic():
            route = PickupRoute.objects.create(
                name=name,
                shift=shift,
                path=path or [],
                active=bool(request.data.get("active", True)),
            )
            for idx, s in enumerate(validated_stops):
                PickupStop.objects.create(
                    route=route,
                    name=s["name"],
                    lat=s["lat"],
                    lng=s["lng"],
                    order=s.get("order", idx),
                    minutes_from_start=s.get("minutes_from_start", idx * 10),
                    active=s.get("active", True),
                )
        return Response(_serialize_route(route), status=status.HTTP_201_CREATED)


class PickupRouteDetailView(APIView):
    permission_classes = [IsStaffOrOwner]

    def delete(self, request, route_id):
        route = get_object_or_404(PickupRoute, pk=route_id)
        route.active = False
        route.save(update_fields=["active", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


# The school serves the Pune area. A pin far outside it is almost always a typo or a
# wrong search result, and would break the pickup round, so refuse it.
SERVICE_LAT = (17.9, 19.1)
SERVICE_LNG = (73.3, 74.5)


def _pickup_payload(learner) -> dict:
    return {
        "learner_id": str(learner.id),
        "mode": learner.pickup_mode,
        "stop_id": str(learner.pickup_stop_id) if learner.pickup_stop_id else None,
        "stop_name": learner.pickup_stop.name if learner.pickup_stop_id else "",
        "pickup_address": learner.pickup_address,
        "lat": float(learner.pickup_lat) if learner.pickup_lat is not None else None,
        "lng": float(learner.pickup_lng) if learner.pickup_lng is not None else None,
    }


class MyPickupUpdateView(APIView):
    permission_classes = [HasRole(User.Role.LEARNER, User.Role.STAFF, User.Role.OWNER)]

    def _learner(self, request, source):
        if request.user.role == User.Role.LEARNER:
            learner = get_object_or_404(Learner.objects.select_related("pickup_stop"), user=request.user)
            given = source.get("learner_id")
            if given and str(given) != str(learner.id):
                return None, Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
            return learner, None
        learner_id = source.get("learner_id")
        if not learner_id:
            return None, Response({"detail": "learner_id is required."}, status=status.HTTP_400_BAD_REQUEST)
        return get_object_or_404(Learner.objects.select_related("pickup_stop"), pk=learner_id), None

    def get(self, request):
        learner, err = self._learner(request, request.query_params)
        if err:
            return err
        return Response(_pickup_payload(learner))

    def patch(self, request):
        learner, err = self._learner(request, request.data)
        if err:
            return err

        mode = str(request.data.get("mode") or "").upper()
        if mode not in (Learner.PickupMode.HOME, Learner.PickupMode.STOP):
            return Response({"detail": "mode must be HOME or STOP."}, status=status.HTTP_400_BAD_REQUEST)

        if mode == Learner.PickupMode.STOP:
            stop_id = request.data.get("stop_id")
            stop = get_object_or_404(PickupStop, pk=stop_id)
            if not stop.active:
                return Response({"detail": "Selected stop is inactive."}, status=status.HTTP_400_BAD_REQUEST)
            learner.pickup_mode = Learner.PickupMode.STOP
            learner.pickup_stop = stop
            learner.save(update_fields=["pickup_mode", "pickup_stop", "updated_at"])
        else:
            lat = request.data.get("lat")
            lng = request.data.get("lng")
            if (lat is None) != (lng is None):
                return Response({"detail": "Send both lat and lng."}, status=status.HTTP_400_BAD_REQUEST)
            if lat is not None:
                try:
                    lat_d = Decimal(str(lat)).quantize(Decimal("0.000001"))
                    lng_d = Decimal(str(lng)).quantize(Decimal("0.000001"))
                except Exception:
                    return Response({"detail": "That location isn't valid."}, status=status.HTTP_400_BAD_REQUEST)
                if not (SERVICE_LAT[0] <= lat_d <= SERVICE_LAT[1] and SERVICE_LNG[0] <= lng_d <= SERVICE_LNG[1]):
                    return Response(
                        {"detail": "That spot is outside our Pune pickup area. Move the pin closer."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                learner.pickup_lat, learner.pickup_lng = lat_d, lng_d
            elif learner.pickup_lat is None:
                return Response(
                    {"detail": "Drop a pin on the map first so the car knows where to come."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            learner.pickup_mode = Learner.PickupMode.HOME
            learner.pickup_stop = None
            if "address" in request.data:
                learner.pickup_address = str(request.data["address"] or "")[:300]
            learner.save(
                update_fields=["pickup_mode", "pickup_stop", "pickup_lat", "pickup_lng", "pickup_address", "updated_at"]
            )
        return Response(_pickup_payload(learner))


class OnMyWayView(APIView):
    permission_classes = [HasRole(User.Role.INSTRUCTOR)]

    def post(self, request, lesson_id):
        lesson = get_object_or_404(
            Lesson.objects.select_related("learner__user", "instructor"),
            pk=lesson_id,
        )
        if lesson.instructor_id != request.user.id:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        now = timezone.now()
        if now < lesson.start - ON_MY_WAY_WINDOW_BEFORE or now > lesson.end:
            return Response(
                {"detail": "On my way is allowed only from 30 minutes before start until lesson end."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if lesson.pickup_started_at is not None:
            return Response(
                {"detail": "Already sent.", "pickup_started_at": lesson.pickup_started_at.isoformat()},
                status=status.HTTP_200_OK,
            )

        lesson.pickup_started_at = now
        lesson.save(update_fields=["pickup_started_at", "updated_at"])

        first_name = lesson.instructor.first_name or lesson.instructor.username
        local_time = timezone.localtime(lesson.start).strftime("%I:%M %p").lstrip("0")
        frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:3000").rstrip("/")
        msg = (
            f"FirstGear: {first_name} is on the way for your {local_time} lesson. "
            f"Track the car: {frontend_url}/tracking?lesson={lesson.id}"
        )
        if lesson.learner is not None:
            notify_users(
                [lesson.learner.user, *notifiable_parents(lesson.learner)],
                msg,
                subject="Your instructor is on the way",
            )

        return Response({"detail": "On my way sent.", "pickup_started_at": now.isoformat()})


class SimulateStepView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, lesson_id):
        if not getattr(settings, "DEMO_MODE", False):
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        if request.user.role not in (User.Role.STAFF, User.Role.OWNER):
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)

        lesson = get_object_or_404(Lesson, pk=lesson_id)
        route = get_object_or_404(PickupRoute, pk=request.data.get("route_id"))
        path = route.path or []
        if not path:
            return Response({"detail": "Route has no path points."}, status=status.HTTP_400_BAD_REQUEST)
        idx = int(request.data.get("index", 0)) % len(path)
        lat, lng = path[idx]
        ping = LocationPing.objects.create(
            lesson=lesson,
            instructor=lesson.instructor,
            lat=Decimal(str(round(float(lat), 6))),
            lng=Decimal(str(round(float(lng), 6))),
            simulated=True,
            recorded_at=timezone.now(),
        )
        return Response(
            {
                "id": str(ping.id),
                "lat": float(ping.lat),
                "lng": float(ping.lng),
                "simulated": True,
                "index": idx,
                "total_points": len(path),
            },
            status=status.HTTP_201_CREATED,
        )


class RoadRouteView(APIView):
    """GET /api/tracking/road-route?points=lat,lng;lat,lng - cached road geometry for the map."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        raw = str(request.query_params.get("points") or "")
        points: list[tuple[float, float]] = []
        try:
            for part in raw.split(";"):
                lat_s, lng_s = part.split(",")
                lat, lng = float(lat_s), float(lng_s)
                if not (math.isfinite(lat) and math.isfinite(lng)):
                    raise ValueError
                points.append((lat, lng))
        except ValueError:
            return Response({"detail": "points must look like lat,lng;lat,lng"}, status=status.HTTP_400_BAD_REQUEST)
        if not 2 <= len(points) <= 25:
            return Response({"detail": "Send between 2 and 25 points."}, status=status.HTTP_400_BAD_REQUEST)
        for lat, lng in points:
            if not (SERVICE_LAT[0] <= lat <= SERVICE_LAT[1] and SERVICE_LNG[0] <= lng <= SERVICE_LNG[1]):
                return Response({"detail": "A point is outside the Pune service area."}, status=status.HTTP_400_BAD_REQUEST)
        return Response(road_route(points))
