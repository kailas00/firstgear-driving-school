"""Put clearly-marked SAMPLE identity and licence images in each demo learner's vault.

They go through the normal upload API, so they are encrypted exactly like real
uploads. Every image says SAMPLE and NOT A REAL DOCUMENT across it.
"""

import io
from datetime import date

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from PIL import Image, ImageDraw, ImageFont
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.accounts.serializers import member_id
from apps.learners.models import Learner
from apps.vault.models import Document

W, H = 1000, 630


def _font(size: int, bold: bool = False):
    for name in (("arialbd.ttf" if bold else "arial.ttf"), "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def _card(title: str, accent: str, rows: list[tuple[str, str]], code: str) -> bytes:
    img = Image.new("RGB", (W, H), "#F6F4EE")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([12, 12, W - 12, H - 12], radius=36, outline="#111111", width=4)
    d.rectangle([12, 60, W - 12, 150], fill=accent)
    d.text((48, 82), title, font=_font(40, True), fill="#111111")
    d.text((48, 24), "FirstGear demo · Pune", font=_font(22), fill="#5E5D57")

    # photo placeholder
    d.rounded_rectangle([48, 190, 268, 450], radius=20, fill="#DAD7CC")
    d.ellipse([113, 225, 203, 315], fill="#A9A599")
    d.rounded_rectangle([88, 330, 228, 430], radius=40, fill="#A9A599")

    y = 195
    for label, value in rows:
        d.text((310, y), label.upper(), font=_font(18, True), fill="#6B6B3A")
        d.text((310, y + 24), value, font=_font(30), fill="#111111")
        y += 66
    d.text((48, H - 80), code, font=_font(26, True), fill="#111111")

    # watermark
    mark = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    md = ImageDraw.Draw(mark)
    md.text((W / 2, H / 2), "SAMPLE · NOT A REAL DOCUMENT", font=_font(54, True), fill=(200, 30, 30, 110), anchor="mm")
    mark = mark.rotate(18, center=(W / 2, H / 2))
    img = Image.alpha_composite(img.convert("RGBA"), mark).convert("RGB")

    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


class Command(BaseCommand):
    help = "Add SAMPLE identity and learner licence images to each demo learner's documents."

    def handle(self, *args, **options):
        staff = User.objects.filter(role__in=[User.Role.OWNER, User.Role.STAFF]).order_by("role").first()
        if staff is None:
            self.stdout.write("No owner or staff user found; run the demo seed first.")
            return
        client = APIClient(SERVER_NAME="localhost")
        client.force_authenticate(user=staff)

        added = 0
        for learner in Learner.objects.select_related("user").filter(user__username__startswith="learner"):
            user = learner.user
            name = user.get_full_name() or user.username
            fg_id = member_id(user)
            samples = [
                (
                    Document.DocType.AADHAAR,
                    "sample-identity-card.png",
                    _card(
                        "Identity card (SAMPLE)",
                        "#D7F25C",
                        [("Name", name), ("Date of birth", "01/01/2004"), ("ID number", "0000 0000 0000"), ("City", "Pune")],
                        f"Demo only · {fg_id}",
                    ),
                ),
                (
                    Document.DocType.LEARNER_LICENCE,
                    "sample-learner-licence.png",
                    _card(
                        "Learner's licence (SAMPLE)",
                        "#C9D6A3",
                        [
                            ("Name", name),
                            ("Licence no.", "DEMO-LL-" + fg_id[-6:]),
                            ("Class", "LMV · MCWG"),
                            ("Valid till", date.today().replace(year=date.today().year + 1).strftime("%d/%m/%Y")),
                        ],
                        f"Demo only · {fg_id}",
                    ),
                ),
            ]
            for doc_type, filename, png in samples:
                if Document.objects.filter(learner=learner, doc_type=doc_type, original_filename=filename).exists():
                    continue
                res = client.post(
                    "/api/vault/documents",
                    {"file": SimpleUploadedFile(filename, png, content_type="image/png"), "doc_type": doc_type, "learner_id": str(learner.id)},
                    format="multipart",
                )
                if res.status_code >= 300:
                    self.stdout.write(f"{user.username} {doc_type}: {res.status_code} {getattr(res, 'data', '')}")
                    continue
                Document.objects.filter(pk=res.data["id"]).update(
                    status=Document.Status.VERIFIED, review_note="Sample document for the demo."
                )
                added += 1
        self.stdout.write(self.style.SUCCESS(f"Added {added} sample documents."))
