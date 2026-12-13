"""128-bit truncated SHA-256 digests and the hash chain (report Eq. 2)."""
import hashlib
import json

DIGEST_BYTES = 16
GENESIS = b"\x00" * DIGEST_BYTES


def canonical(doc) -> bytes:
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), default=str).encode()


def h128(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()[:DIGEST_BYTES]


def fingerprint(doc) -> bytes:
    """fp_v = H128(canonical JSON of version v)."""
    return h128(canonical(doc))


def chain_link(fp: bytes, prev_link: bytes) -> bytes:
    """link_v = H128(fp_v || link_{v-1})."""
    return h128(bytes(fp) + bytes(prev_link))
