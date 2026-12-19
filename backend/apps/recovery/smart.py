"""Smart rescheduling after a breakdown: the system moves lessons itself.

1. The lesson running on the broken car right now is stopped and its hours are given back.
2. Each later lesson on that car first tries the same time with another free car
   (and instructor if needed). That move is made straight away and the learner is told.
3. Lessons that can't stay at the same time are left for the learner to pick a new
   time (or for staff); the learner is told the options are in the app.
"""

from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.core.audit import log_audit
from apps.learners.access import notifiable_parents
from apps.lessons.models import Lesson
from apps.notifications.senders import send_quietly

from .engine import _has_conflict
from .models import RecoveryOption, RecoveryPlan


def _tell(lesson, msg):
    phones = []
    if lesson.learner is not None:
        phones.append(lesson.learner.user.phone)
        phones += [p.phone for p in notifiable_parents(lesson.learner)]
    for phone in filter(None, phones):
        transaction.on_commit(lambda p=phone, m=msg: send_quietly(p, m))


def stop_current_lesson(vehicle, actor, now=None) -> list[Lesson]:
    """The lesson happening on this car right now can't go on: stop it and give the hours back."""
    now = now or timezone.now()
    stopped = []
    for lesson in Lesson.objects.select_related("learner__user").filter(
        vehicle=vehicle, status=Lesson.Status.SCHEDULED, start__lte=now, end__gt=now
    ):
        lesson.status = Lesson.Status.BREAKDOWN_AFFECTED
        lesson.save(update_fields=["status", "updated_at"])
        try:
            from apps.lessons.credits import restore_for_school_cancel

            restore_for_school_cancel(lesson, "Car broke down during the lesson", actor=actor)
        except Exception:
            pass
        _tell(lesson, "FirstGear: Your lesson was stopped because the car broke down. Your hours are back; book a new time in the app.")
        stopped.append(lesson)
    return stopped


def auto_apply(plan: RecoveryPlan | None, actor) -> dict:
    """Make every same-time swap the plan found; return what was moved and what still needs a new time."""
    moved, needs_time = [], []
    if plan is None:
        return {"moved": moved, "needs_new_time": needs_time}
    from .engine import affected_lessons

    for lesson in affected_lessons(plan.trigger):
        options = [
            o
            for o in plan.options.select_related("new_vehicle", "new_instructor").filter(lesson=lesson).order_by("rank")
            if o.new_start == lesson.start
        ]
        done = False
        for opt in options:
            if _has_conflict(
                opt.new_start, opt.new_end, opt.new_vehicle_id, opt.new_instructor_id,
                lesson.learner_id, [], exclude_lesson_id=lesson.id,
            ):
                continue
            try:
                with transaction.atomic():
                    lesson.vehicle = opt.new_vehicle
                    lesson.instructor = opt.new_instructor
                    lesson.save(update_fields=["vehicle", "instructor", "updated_at"])
                    opt.chosen = True
                    opt.save(update_fields=["chosen", "updated_at"])
            except IntegrityError:
                continue
            when = timezone.localtime(lesson.start).strftime("%d %b, %I:%M %p")
            _tell(
                lesson,
                f"FirstGear: Same time ({when}), new car {opt.new_vehicle.name} "
                f"with {opt.new_instructor.get_full_name() or opt.new_instructor.username}. Nothing to do.",
            )
            log_audit(actor, "AUTO_MOVE", "Lesson", str(lesson.id), metadata={"plan": str(plan.id)})
            moved.append(lesson)
            done = True
            break
        if not done:
            _tell(lesson, "FirstGear: The car for your lesson broke down and no other car is free then. Please pick a new time in the app.")
            log_audit(actor, "NEEDS_NEW_TIME", "Lesson", str(lesson.id), metadata={"plan": str(plan.id)})
            needs_time.append(lesson)
    if not needs_time:
        plan.status = RecoveryPlan.Status.APPROVED
        plan.approved_at = timezone.now()
        plan.choices_json = {"auto": True}
        plan.save(update_fields=["status", "approved_at", "choices_json", "updated_at"])
    return {"moved": moved, "needs_new_time": needs_time}
