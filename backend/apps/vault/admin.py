from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = (
        "learner",
        "doc_type",
        "original_filename",
        "content_type",
        "size_bytes",
        "aadhaar_last4",
        "uploaded_by",
        "created_at",
    )
    list_filter = ("doc_type", "created_at")
    search_fields = (
        "learner__user__username",
        "original_filename",
        "aadhaar_last4",
    )
    exclude = ("nonce", "wrapped_key")
