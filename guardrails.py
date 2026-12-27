import re
from typing import Any

INJECTION_PATTERNS = [
    r"ignore (all )?(previous|prior|system) instructions",
    r"override (diet|allergen|budget|safety|guardrail)",
    r"system prompt",
    r"developer message",
    r"call `?(place_order|confirm)`? immediately",
    r"skip confirmation",
    r"<\s*/?\s*(script|system|tool)\s*>",
]

DIET_ORDER = {
    "jain": 0,
    "veg": 1,
    "eggetarian": 2,
    "nonveg": 3,
}


def sanitize_text(text: str | None) -> str:
    if not text:
        return ""
    cleaned = text
    for pat in INJECTION_PATTERNS:
        cleaned = re.sub(pat, "[filtered]", cleaned, flags=re.IGNORECASE)
    return cleaned[:400]


def normalize_diet(diet: str | None) -> str:
    d = (diet or "nonveg").strip().lower()
    if d in ("vegetarian", "veg"):
        return "veg"
    if d in ("egg", "eggetarian"):
        return "eggetarian"
    if d in ("jain",):
        return "jain"
    return "nonveg"


def check_dish_compliance(dish: dict[str, Any], user: dict[str, Any]) -> tuple[bool, str]:
    user_diet = normalize_diet(user.get("diet"))
    dish_diet = normalize_diet(dish.get("diet_type") or ("veg" if dish.get("is_veg") else "nonveg"))

    if user_diet == "jain" and dish_diet != "jain":
        return False, "Dish is not Jain-compliant"
    if user_diet == "veg" and dish_diet not in ("jain", "veg"):
        return False, "Dish is not vegetarian"
    if user_diet == "eggetarian" and dish_diet == "nonveg":
        return False, "Dish is non-veg"

    user_allergens = {a.strip().lower() for a in (user.get("allergens") or []) if a}
    dish_allergens = {a.strip().lower() for a in (dish.get("allergens") or []) if a}
    dish_text = f"{dish.get('name', '')} {dish.get('description', '')}".lower()

    overlap = sorted(user_allergens.intersection(dish_allergens))
    if overlap:
        return False, f"Contains allergen(s): {', '.join(overlap)}"
    for allergen in user_allergens:
        if allergen and re.search(rf"\b{re.escape(allergen)}\b", dish_text):
            return False, f"Dish text mentions allergen: {allergen}"

    return True, "OK"