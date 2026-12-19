from django.contrib import admin

from .models import Document, VaultKey


@admin.register(VaultKey)
class VaultKeyAdmin(admin.ModelAdmin):
    list_display = ("version", "alg", "is_active", "created_at")
    exclude = ("x25519_secret_encrypted", "x25519_secret_nonce", "mlkem_secret_encrypted", "mlkem_secret_nonce")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("learner", "doc_type", "original_filename", "alg", "key_version", "erased_at", "created_at")
    list_filter = ("doc_type", "alg", "erased_at")
    search_fields = ("learner__user__username", "original_filename", "aadhaar_last4")
    exclude = ("wrapped_key", "nonce", "wrap_nonce", "ephemeral_x25519_pk", "mlkem_ciphertext")
