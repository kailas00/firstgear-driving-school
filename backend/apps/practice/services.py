import random
from datetime import timedelta

from django.db import transaction
from django.db.models import Avg
from django.utils import timezone

from apps.lessons.models import SkillRating
from apps.licensing.models import MockQuestion, MockTestAttempt

from .models import MockAnswer, PracticeSession

SESSION_QUESTION_COUNT = 15
PER_CATEGORY_TARGET = 5
TIME_LIMIT = timedelta(minutes=10)
GRACE_WINDOW = timedelta(seconds=30)
PASS_PCT = 60.0


class PracticeError(ValueError):
    """Raised when a practice session action violates rules."""


def pick_balanced_questions(count: int = SESSION_QUESTION_COUNT) -> list[MockQuestion]:
    chosen: list[MockQuestion] = []
    chosen_ids: set = set()

    for category in (
        MockQuestion.Category.SIGNS,
        MockQuestion.Category.RULES,
        MockQuestion.Category.SAFETY,
    ):
        pool = list(MockQuestion.objects.filter(is_active=True, category=category))
        random.shuffle(pool)
        take = pool[:PER_CATEGORY_TARGET]
        chosen.extend(take)
        chosen_ids.update(q.id for q in take)

    if len(chosen) < count:
        extras = list(
            MockQuestion.objects.filter(is_active=True).exclude(id__in=chosen_ids)
        )
        random.shuffle(extras)
        chosen.extend(extras[: count - len(chosen)])

    random.shuffle(chosen)
    return chosen


def start_session(learner, *, now=None) -> tuple[PracticeSession, list[MockQuestion]]:
    if now is None:
        now = timezone.now()
    questions = pick_balanced_questions(SESSION_QUESTION_COUNT)
    if not questions:
        raise PracticeError("No active mock test questions available.")
    session = PracticeSession.objects.create(
        learner=learner,
        question_ids=[str(q.id) for q in questions],
        started_at=now,
    )
    return session, questions


def grade_session(
    session: PracticeSession,
    answers: list[dict],
    *,
    now=None,
) -> dict:
    if now is None:
        now = timezone.now()
    if session.submitted_at is not None:
        raise PracticeError("This practice test has already been submitted.")
    if now - session.started_at > TIME_LIMIT + GRACE_WINDOW:
        raise PracticeError("Time limit expired for this practice test.")

    allowed_ids = set(str(qid) for qid in session.question_ids)
    answer_map: dict[str, int | None] = {}
    for item in answers:
        qid = str(item.get("question_id") or "")
        if qid not in allowed_ids:
            raise PracticeError("Answer contains a question not belonging to this session.")
        raw_idx = item.get("chosen_index")
        answer_map[qid] = int(raw_idx) if raw_idx is not None else None

    questions = list(MockQuestion.objects.filter(id__in=session.question_ids))
    q_by_id = {str(q.id): q for q in questions}

    score = 0
    breakdown: dict[str, dict] = {}
    review: list[dict] = []

    with transaction.atomic():
        attempt = MockTestAttempt.objects.create(
            learner=session.learner,
            score=0,
            total=len(session.question_ids),
            taken_at=now,
        )
        for qid in session.question_ids:
            q = q_by_id[str(qid)]
            chosen = answer_map.get(str(qid))
            is_correct = chosen is not None and chosen == q.correct_index
            if is_correct:
                score += 1
            MockAnswer.objects.create(
                attempt=attempt,
                question=q,
                chosen_index=chosen,
                correct=is_correct,
            )
            cat = breakdown.setdefault(q.category, {"correct": 0, "total": 0})
            cat["total"] += 1
            if is_correct:
                cat["correct"] += 1
            review.append(
                {
                    "question_id": str(q.id),
                    "text": q.text,
                    "category": q.category,
                    "options": q.options,
                    "chosen_index": chosen,
                    "correct_index": q.correct_index,
                    "correct": is_correct,
                }
            )

        attempt.score = score
        attempt.save(update_fields=["score", "updated_at"])
        session.submitted_at = now
        session.attempt = attempt
        session.save(update_fields=["submitted_at", "attempt", "updated_at"])

    total = len(session.question_ids)
    pct = round((score / total) * 100.0, 1) if total else 0.0
    passed = pct >= PASS_PCT
    return {
        "attempt_id": str(attempt.id),
        "score": score,
        "total": total,
        "percent": pct,
        "passed": passed,
        "label": "Pass" if passed else "Practise more",
        "by_category": breakdown,
        "review": review,
    }


def readiness_label(score: float) -> str:
    if score >= 80:
        return "Test ready"
    if score >= 60:
        return "Almost there"
    return "Keep practising"


def compute_readiness_value(
    mock_pct: float | None,
    skill_avg_1_to_5: float | None,
) -> tuple[float | None, str]:
    if mock_pct is None and skill_avg_1_to_5 is None:
        return None, "No mock tests or lesson ratings yet"
    if skill_avg_1_to_5 is None:
        return round(mock_pct, 1), "No lesson ratings yet"
    skill_pct = (skill_avg_1_to_5 / 5.0) * 100.0
    if mock_pct is None:
        return round(skill_pct, 1), "No mock tests yet"
    return round(0.5 * mock_pct + 0.5 * skill_pct, 1), ""


def readiness_for_learner(learner) -> dict:
    last_attempts = list(
        MockTestAttempt.objects.filter(learner=learner)
        .order_by("-taken_at")[:3]
    )
    mock_pct = None
    if last_attempts:
        pcts = [(a.score / a.total) * 100.0 for a in last_attempts if a.total > 0]
        if pcts:
            mock_pct = sum(pcts) / len(pcts)

    avg_skill = SkillRating.objects.filter(report__lesson__learner=learner).aggregate(
        avg=Avg("score")
    )["avg"]
    skill_avg = float(avg_skill) if avg_skill is not None else None

    score, note = compute_readiness_value(mock_pct, skill_avg)
    return {
        "learner_id": str(learner.id),
        "score": score,
        "label": readiness_label(score) if score is not None else "Not enough data",
        "mock_avg_pct": round(mock_pct, 1) if mock_pct is not None else None,
        "skill_avg": round(skill_avg, 2) if skill_avg is not None else None,
        "note": note,
        "recent_attempts": [
            {
                "id": str(a.id),
                "score": a.score,
                "total": a.total,
                "taken_at": a.taken_at.isoformat(),
            }
            for a in last_attempts
        ],
    }
