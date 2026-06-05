"""Turn a product row into a UGC ad script/prompt for Arcads.

The output is a short, spoken-word UGC script — the kind a creator would say
to camera while holding the product. It is intentionally template-driven and
deterministic so runs are reproducible and easy to test.
"""

from __future__ import annotations

from agency.models import BrandRow


def build_prompt(row: BrandRow) -> str:
    """Write a first-person UGC script for one product.

    Keeps it conversational, leads with a hook built from the angle, names the
    product naturally, and ends on a soft call to action.
    """
    brand = row.brand.strip()
    product = row.product.strip()
    angle = row.angle.strip().rstrip(".")

    hook = f"Okay, I have to talk about the {product} from {brand}."
    promise = f"Honestly? {angle.capitalize()} — and I was skeptical too."
    proof = (
        "I've been using it every day, and the difference is real. "
        "It just fits into my routine without me thinking about it."
    )
    cta = f"If you've been on the fence, the {product} is the one to try. Link's right here."

    return "\n".join([hook, promise, proof, cta])
