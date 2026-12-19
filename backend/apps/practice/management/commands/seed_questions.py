from django.core.management.base import BaseCommand

from apps.licensing.models import MockQuestion

QUESTIONS = [
    # SIGNS (10)
    ("What does a red octagonal sign tell a driver to do?", ["Stop completely", "Slow down", "Give way", "Turn back"], 0, "SIGNS"),
    ("What does a red inverted triangle sign mean?", ["No parking", "Give way to traffic on main road", "School zone", "Hospital ahead"], 1, "SIGNS"),
    ("What does a blue circular sign with a left arrow indicate?", ["Mandatory left turn", "Left turn prohibited", "One-way ends", "U-turn allowed"], 0, "SIGNS"),
    ("What does a red circle with a diagonal slash over a horn mean?", ["Honk twice", "No horn zone", "Siren testing area", "Emergency lane"], 1, "SIGNS"),
    ("What does a triangular sign showing a walking child warn about?", ["Playground inside", "School zone ahead", "No pedestrians", "Bus depot"], 1, "SIGNS"),
    ("What does a red-bordered circle with '40' inside mean?", ["Minimum speed 40", "Speed limit 40 km/h", "Route 40", "40 metres to exit"], 1, "SIGNS"),
    ("What does a red circle with a single diagonal line over 'P' indicate?", ["Parking allowed", "No parking", "Permit parking", "Paid parking"], 1, "SIGNS"),
    ("What does a red circle with an 'X' cross over 'P' mean?", ["Parking after 6 PM", "No stopping or standing", "Heavy vehicles only", "Two-wheeler parking"], 1, "SIGNS"),
    ("What does a triangular sign with a curved wavy line signify?", ["Slippery road ahead", "Bridge ends", "Parking ramp", "Straight road"], 0, "SIGNS"),
    ("What does a blue rectangular sign with a white bed symbol indicate?", ["Hotel zone", "Hospital nearby", "Rest area for trucks", "Toll gate"], 1, "SIGNS"),
    # RULES (10)
    ("Which side of a two-way road must you drive on in India?", ["Right side", "Centre lane", "Left side", "Road shoulder"], 2, "RULES"),
    ("What is the minimum age for a gearless scooter under 50 cc licence in India?", ["14 years", "16 years", "18 years", "21 years"], 1, "RULES"),
    ("What is the minimum age to hold a private car driving licence in India?", ["16 years", "17 years", "18 years", "20 years"], 2, "RULES"),
    ("How many days must you wait after receiving an LL before taking the DL test?", ["7 days", "15 days", "30 days", "60 days"], 2, "RULES"),
    ("Which documents must you be able to show when stopped by traffic police?", ["Driving licence, RC, insurance and PUC", "Only Aadhaar card", "Only vehicle invoice", "Only learner receipt"], 0, "RULES"),
    ("Where is overtaking strictly prohibited?", ["Clear straight road", "On a bend, crest, or pedestrian crossing", "Wide highway lane", "After signalling"], 1, "RULES"),
    ("What is the valid colour of a private passenger car number plate in India?", ["Yellow with black text", "White with black text", "Red with white text", "Blue with white text"], 1, "RULES"),
    ("What must a driver do at a zebra crossing when pedestrians are waiting?", ["Accelerate quickly", "Sound the horn continuously", "Stop and let pedestrians cross", "Drive on the footpath"], 2, "RULES"),
    ("Using a handheld mobile phone while driving is:", ["Allowed below 30 km/h", "Allowed at red lights only", "A punishable traffic offence", "Allowed for navigation calls"], 2, "RULES"),
    ("Who has priority at a roundabout in India?", ["Traffic already inside on your right", "Vehicles honking loudly", "Vehicles approaching from the left", "Fastest vehicle"], 0, "RULES"),
    # SAFETY (10)
    ("When driving in heavy rain or fog, which headlights should you use?", ["High beam only", "Low beam headlights", "Parking lights only", "Turn lights off"], 1, "SAFETY"),
    ("Why is the two-second rule recommended while following another vehicle?", ["To overtake faster", "To keep a safe stopping distance", "To reduce horn use", "To save fuel only"], 1, "SAFETY"),
    ("When is wearing a seat belt mandatory in a moving car?", ["On highways only", "Front seats only", "Driver and all passengers with belts", "Above 60 km/h only"], 2, "SAFETY"),
    ("What should you check before opening your car door into traffic?", ["Only the dashboard clock", "Side mirror and blind spot over your shoulder", "Fuel gauge", "Radio volume"], 1, "SAFETY"),
    ("If your car starts skidding on a wet road, you should:", ["Slam the brakes hard", "Ease off the accelerator and steer gently into the skid", "Pull the handbrake", "Shift to reverse"], 1, "SAFETY"),
    ("Before changing lanes, the correct mirror-signal-manoeuvre order is:", ["Turn first, then signal", "Check mirrors, signal, check blind spot, then change", "Signal after changing", "Honk continuously"], 1, "SAFETY"),
    ("How should you park on a downhill slope with a curb?", ["Turn front wheels toward the curb and apply parking brake", "Leave car in neutral only", "Turn wheels away from curb", "Leave engine idling"], 0, "SAFETY"),
    ("When approaching a blinded intersection with no traffic light, you should:", ["Speed through quickly", "Slow down, check both sides, proceed cautiously", "Keep eyes only on the left", "Flash high beam continuously"], 1, "SAFETY"),
    ("What does a steady amber traffic light warn you to do?", ["Speed up to beat red", "Prepare to stop safely before the stop line", "Ignore it if road looks empty", "Reverse back"], 1, "SAFETY"),
    ("When riding a scooter, what helmet requirement applies in India?", ["Optional in cities", "ISI-marked helmet worn and strapped", "Cap is acceptable", "Only on highways"], 1, "SAFETY"),
]


class Command(BaseCommand):
    help = "Top up the mock question bank to at least 30 Indian RTO-style questions (idempotent)."

    def handle(self, *args, **options):
        created = 0
        for text, options_list, correct_index, category in QUESTIONS:
            _, was_created = MockQuestion.objects.get_or_create(
                text=text,
                defaults={
                    "options": options_list,
                    "correct_index": correct_index,
                    "category": category,
                    "is_active": True,
                },
            )
            if was_created:
                created += 1
        total = MockQuestion.objects.filter(is_active=True).count()
        self.stdout.write(
            self.style.SUCCESS(f"Added {created} questions; total active mock questions: {total}.")
        )
