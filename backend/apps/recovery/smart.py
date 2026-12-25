"""Smart rescheduling after a breakdown or an instructor's time off: the system moves lessons itself.

1. The lesson running on the broken car right now is stopped and its hours are given back.
2. Each later lesson on that car first tries the same time with another free car
   (and instructor if needed). That move is made straight away and the learner is told.
3. Lessons that can't stay at the same time are left for the learner to pick a new
   time (or for staff); the learner is told the options are in the app.
"""

from django.db import transaction
from django.utils import timezone

from apps.core.audit import log_audit
from apps.billing.services import void_extra_hours_bill
from apps.learners.access import notifiable_parents
from apps.lessons.credits import restore_for_school_cancel
from apps.lessons.models import Lesson
from apps.lessons.timetable import lock_timetable
from apps.notifications.senders import notify_users

from .engine import _move_to, affected_lessons, option_still_free
from .models import RecoveryOption, RecoveryPlan


def _tell(lesson, msg):
    if lesson.learner is not None:
        people = [lesson.learner.user, *notifiable_parents(lesson.learner)]
        transaction.on_commit(
            lambda ps=people, m=msg: notify_users(ps, m, subject="Change to your lesson")
        )


def stop_current_lesson(vehicle, actor, now=None) -> list[Lesson]:
    """The lesson happening on this car right now can't go on: stop it and give the hours back."""
    now = now or timezone.now()
    stopped = []
    for lesson in Lesson.objects.select_related("learner__user").filter(
        vehicle=vehicle, status=Lesson.Status.SCHEDULED, start__lte=now, end__gt=now
    ):
        lesson.status = Lesson.Status.BREAKDOWN_AFFECTED
        lesson.save(update_fields=["status", "updated_at"])
        restore_for_school_cancel(lesson, "Car broke down during the lesson", actor=actor)
        void_extra_hours_bill(lesson, actor=actor)
        _tell(lesson, "FirstGear: Your lesson was stopped because the car broke down. Your hours are back; book a new time in the app.")
        stopped.append(lesson)
    return stopped


@transaction.atomic
def auto_apply(plan: RecoveryPlan | None, actor) -> dict:
    """Make every same-time swap the plan found; return what was moved and what still needs a new time."""
    moved, needs_time = [], []
    if plan is None:
        return {"moved": moved, "needs_new_time": needs_time}
    lock_timetable()
    car_problem = plan.trigger.vehicle_id is not None
    why = "The car for your lesson broke down" if car_problem else "Your instructor is away that day"
    for lesson in affected_lessons(plan.trigger):
        options = [
            o
            for o in plan.options.select_related("new_vehicle", "new_instructor").filter(lesson=lesson).order_by("rank")
            if o.new_start == lesson.start
        ]
        done = False
        for opt in options:
            if not option_still_free(opt, lesson) or not _move_to(lesson, opt):
                continue
            when = timezone.localtime(lesson.start).strftime("%d %b, %I:%M %p")
            _tell(
                lesson,
                f"FirstGear: {why}, so we changed it. Same time ({when}), now in {opt.new_vehicle.name} "
                f"with {opt.new_instructor.get_full_name() or opt.new_instructor.username}. Nothing to do.",
            )
            log_audit(actor, "AUTO_MOVE", "Lesson", str(lesson.id), metadata={"plan": str(plan.id)})
            moved.append(lesson)
            done = True
            break
        if not done:
            _tell(lesson, f"FirstGear: {why} and nobody else is free then. Please pick a new time in the app.")
            log_audit(actor, "NEEDS_NEW_TIME", "Lesson", str(lesson.id), metadata={"plan": str(plan.id)})
            needs_time.append(lesson)
    if not needs_time:
        plan.status = RecoveryPlan.Status.APPROVED
        plan.approved_at = timezone.now()
        plan.choices_json = {"auto": True}
        plan.save(update_fields=["status", "approved_at", "choices_json", "updated_at"])
    return {"moved": moved, "needs_new_time": needs_time}
