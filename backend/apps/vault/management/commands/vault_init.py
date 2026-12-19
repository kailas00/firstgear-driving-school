from django.core.management.base import BaseCommand, CommandError

from apps.vault.crypto import (
    HYBRID_ALG,
    VaultCryptoError,
    encrypt_secret,
    generate_vault_keypair,
    load_master_key,
)
from apps.vault.models import VaultKey


class Command(BaseCommand):
    help = "Generate the active hybrid X25519 + ML-KEM-768 vault keypair (idempotent)."

    def handle(self, *args, **options):
        existing = VaultKey.objects.filter(is_active=True).first()
        if existing is not None:
            self.stdout.write(
                self.style.SUCCESS(f"Vault key v{existing.version} already active.")
            )
            return

        try:
            master_key = load_master_key()
        except VaultCryptoError as exc:
            raise CommandError(str(exc)) from exc

        kp = generate_vault_keypair()
        enc_x_sk = encrypt_secret(kp.x25519_sk_bytes, master_key)
        enc_ml_sk = encrypt_secret(kp.mlkem_sk_bytes, master_key)

        latest = VaultKey.objects.order_by("-version").first()
        next_version = (latest.version + 1) if latest else 1

        vk = VaultKey.objects.create(
            version=next_version,
            alg=HYBRID_ALG,
            x25519_public_key=kp.x25519_pk_bytes,
            x25519_secret_encrypted=enc_x_sk.ciphertext,
            x25519_secret_nonce=enc_x_sk.nonce,
            mlkem_public_key=kp.mlkem_pk_bytes,
            mlkem_secret_encrypted=enc_ml_sk.ciphertext,
            mlkem_secret_nonce=enc_ml_sk.nonce,
            is_active=True,
        )
        self.stdout.write(
            self.style.SUCCESS(f"Initialized VaultKey v{vk.version} ({vk.alg}).")
        )
