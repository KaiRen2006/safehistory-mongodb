import random
import uuid

def make_record(record_id: str) -> dict:
    return {
        "_id": record_id,
        "name": f"customer-{record_id[:8]}",
        "email": f"user{record_id[:6]}@example.com",
        "balance": 1000.0,
        "address": {
            "street": "1 Main St",
            "city": "Subang Jaya",
            "country": "MY",
        },
        "tags": ["new"],
        "notes": "initial",
        "version": 0,
    }

def make_uneven_change(record: dict, rng: random.Random) -> dict:
    """Return a mutated copy with uneven change sizes (small/medium/large)."""
    new = dict(record)
    new["version"] = record.get("version", 0) + 1
    size_class = rng.choice(["small", "small", "medium", "large"])
    if size_class == "small":
        new["notes"] = f"note-{rng.randint(0, 999)}"
    elif size_class == "medium":
        new["address"] = {
            "street": f"{rng.randint(1, 999)} New St",
            "city": "Kuala Lumpur",
            "country": "MY",
        }
        new["tags"] = [f"tag-{rng.randint(0, 99)}" for _ in range(5)]
    else:  # large
        new["big_field"] = "x" * rng.choice([500, 1000, 2000])
        new["address"] = {"street": "99 Large Ave", "city": "Penang", "country": "MY"}
    return new

def new_record_id() -> str:
    return uuid.uuid4().hex