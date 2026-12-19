import base64
import os
from dataclasses import dataclass
from uuid import UUID

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import (
    X25519PrivateKey,
    X25519PublicKey,
)
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from django.conf import settings
from pqcrypto import ml_kem_768

HYBRID_ALG = "X25519+ML-KEM-768/AES-256-GCM"
HKDF_INFO = b"firstgear-vault-v1"
MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB
DATA_KEY_BYTES = 32
NONCE_BYTES = 12


class VaultCryptoError(Exception):
    """Raised when vault encryption, decryption, or key wrapping fails."""


@dataclass(frozen=True)
class EncryptedBlob:
    ciphertext: bytes
    nonce: bytes


@dataclass(frozen=True)
class WrappedKey:
    wrapped_key: bytes
    wrap_nonce: bytes
    ephemeral_x25519_pk: bytes
    mlkem_ciphertext: bytes
    alg: str = HYBRID_ALG


@dataclass(frozen=True)
class VaultKeypair:
    x25519_sk_bytes: bytes
    x25519_pk_bytes: bytes
    mlkem_sk_bytes: bytes
    mlkem_pk_bytes: bytes


def detect_allowed_file_type(data: bytes) -> tuple[str, str] | None:
    """Validate file type strictly by magic bytes (PDF, JPEG, PNG)."""
    if data.startswith(b"%PDF"):
        return ("application/pdf", ".pdf")
    if data.startswith(b"\xff\xd8\xff"):
        return ("image/jpeg", ".jpg")
    if data.startswith(b"\x89PNG"):
        return ("image/png", ".png")
    return None


def load_master_key() -> bytes:
    raw = (getattr(settings, "VAULT_MASTER_KEY", "") or "").strip()
    if not raw:
        raise VaultCryptoError("VAULT_MASTER_KEY is not configured.")
    try:
        key = base64.b64decode(raw, validate=True)
    except ValueError as exc:
        raise VaultCryptoError("VAULT_MASTER_KEY is not valid base64.") from exc
    if len(key) != DATA_KEY_BYTES:
        raise VaultCryptoError("VAULT_MASTER_KEY must decode to 32 bytes.")
    return key


def generate_vault_keypair() -> VaultKeypair:
    x_sk = X25519PrivateKey.generate()
    x_pk = x_sk.public_key()
    x_sk_bytes = x_sk.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    x_pk_bytes = x_pk.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    mlkem_pk, mlkem_sk = ml_kem_768.keygen()
    return VaultKeypair(
        x25519_sk_bytes=x_sk_bytes,
        x25519_pk_bytes=x_pk_bytes,
        mlkem_sk_bytes=mlkem_sk,
        mlkem_pk_bytes=mlkem_pk,
    )


def encrypt_secret(plaintext: bytes, master_key: bytes) -> EncryptedBlob:
    nonce = os.urandom(NONCE_BYTES)
    ciphertext = AESGCM(master_key).encrypt(nonce, plaintext, None)
    return EncryptedBlob(ciphertext=ciphertext, nonce=nonce)


def decrypt_secret(blob: EncryptedBlob, master_key: bytes) -> bytes:
    try:
        return AESGCM(master_key).decrypt(blob.nonce, blob.ciphertext, None)
    except InvalidTag as exc:
        raise VaultCryptoError("Failed to decrypt vault secret key.") from exc


def encrypt_file(data: bytes, doc_id: UUID, data_key: bytes) -> EncryptedBlob:
    nonce = os.urandom(NONCE_BYTES)
    aad = doc_id.bytes
    ciphertext = AESGCM(data_key).encrypt(nonce, data, aad)
    return EncryptedBlob(ciphertext=ciphertext, nonce=nonce)


def decrypt_file(blob: EncryptedBlob, doc_id: UUID, data_key: bytes) -> bytes:
    aad = doc_id.bytes
    try:
        return AESGCM(data_key).decrypt(blob.nonce, blob.ciphertext, aad)
    except InvalidTag as exc:
        raise VaultCryptoError("Document authentication failed.") from exc


def _derive_kek(ss_x25519: bytes, ss_mlkem: bytes, eph_pk: bytes, mlkem_ct: bytes) -> bytes:
    return HKDF(
        algorithm=hashes.SHA256(),
        length=DATA_KEY_BYTES,
        salt=eph_pk + mlkem_ct,
        info=HKDF_INFO,
    ).derive(ss_x25519 + ss_mlkem)


def wrap_key(
    data_key: bytes,
    vault_x25519_pk_bytes: bytes,
    vault_mlkem_pk_bytes: bytes,
) -> WrappedKey:
    eph_sk = X25519PrivateKey.generate()
    eph_pk_bytes = eph_sk.public_key().public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    peer_pk = X25519PublicKey.from_public_bytes(bytes(vault_x25519_pk_bytes))
    ss_x25519 = eph_sk.exchange(peer_pk)

    mlkem_ct, ss_mlkem = ml_kem_768.encaps(bytes(vault_mlkem_pk_bytes))
    kek = _derive_kek(ss_x25519, ss_mlkem, eph_pk_bytes, mlkem_ct)

    wrap_nonce = os.urandom(NONCE_BYTES)
    wrapped = AESGCM(kek).encrypt(wrap_nonce, data_key, None)
    return WrappedKey(
        wrapped_key=wrapped,
        wrap_nonce=wrap_nonce,
        ephemeral_x25519_pk=eph_pk_bytes,
        mlkem_ciphertext=mlkem_ct,
        alg=HYBRID_ALG,
    )


def unwrap_key(
    wrapped: WrappedKey,
    vault_x25519_sk_bytes: bytes,
    vault_mlkem_sk_bytes: bytes,
) -> bytes:
    x_sk = X25519PrivateKey.from_private_bytes(bytes(vault_x25519_sk_bytes))
    eph_pk = X25519PublicKey.from_public_bytes(bytes(wrapped.ephemeral_x25519_pk))
    ss_x25519 = x_sk.exchange(eph_pk)

    ss_mlkem = ml_kem_768.decaps(
        bytes(vault_mlkem_sk_bytes),
        bytes(wrapped.mlkem_ciphertext),
    )
    kek = _derive_kek(
        ss_x25519,
        ss_mlkem,
        bytes(wrapped.ephemeral_x25519_pk),
        bytes(wrapped.mlkem_ciphertext),
    )
    try:
        return AESGCM(kek).decrypt(
            bytes(wrapped.wrap_nonce),
            bytes(wrapped.wrapped_key),
            None,
        )
    except InvalidTag as exc:
        raise VaultCryptoError("Failed to unwrap document key.") from exc
