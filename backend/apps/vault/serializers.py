from rest_framework import serializers

from .models import Document


class DocumentMetadataSerializer(serializers.ModelSerializer):
    learner_name = serializers.SerializerMethodField()
    masked_aadhaar = serializers.CharField(read_only=True)
    is_erased = serializers.SerializerMethodField()
    opened_by_me = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = [
            "id",
            "learner",
            "learner_name",
            "doc_type",
            "original_filename",
            "content_type",
            "size_bytes",
            "alg",
            "key_version",
            "aadhaar_last4",
            "masked_aadhaar",
            "erased_at",
            "is_erased",
            "status",
            "review_note",
            "opened_by_me",
            "uploaded_by",
            "created_at",
        ]
        read_only_fields = fields

    def get_learner_name(self, obj):
        return obj.learner.user.get_full_name() or obj.learner.user.username

    def get_is_erased(self, obj):
        return obj.erased_at is not None

    def get_opened_by_me(self, obj):
        """True once the current user has opened this file (needed before marking it checked)."""
        return str(obj.id) in self.context.get("opened_ids", set())
