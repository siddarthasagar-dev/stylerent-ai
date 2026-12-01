import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class StructuredQueryIntent:
    raw_query: str = ""
    occasion: Optional[str] = None
    style: Optional[str] = None
    category: Optional[str] = None
    color: Optional[str] = None
    size: Optional[str] = None
    min_budget: Optional[float] = None
    max_budget: Optional[float] = None
    desired_attributes: List[str] = field(default_factory=list)
    negated_attributes: List[str] = field(default_factory=list)
    negated_colors: List[str] = field(default_factory=list)
    keywords: List[str] = field(default_factory=list)
    mapped_colloquialisms: Dict[str, str] = field(default_factory=dict)


COLLOQUIAL_VIBE_MAP: Dict[str, Dict[str, str]] = {
    "bridgerton": {"style": "Royal", "occasion": "Party", "attribute": "cape"},
    "cottagecore": {"style": "Bohemian", "occasion": "Casual", "attribute": "floral"},
    "old money": {"style": "Minimalist", "occasion": "Formal", "attribute": "tailored"},
    "royal": {"style": "Royal", "occasion": "Wedding", "attribute": "embroidered"},
    "sangeet": {"style": "Traditional", "occasion": "Wedding", "attribute": "embroidered"},
    "mehendi": {"style": "Traditional", "occasion": "Festive", "attribute": "floral"},
    "haldi": {"style": "Traditional", "occasion": "Festive", "color": "Yellow"},
    "reception": {"style": "Royal", "occasion": "Wedding", "attribute": "sequin"},
    "cocktail": {"style": "Contemporary", "occasion": "Party", "attribute": "sequin"},
    "office": {"style": "Minimalist", "occasion": "Formal", "attribute": "tailored"},
    "chic": {"style": "Contemporary", "occasion": "Party"},
    "boho": {"style": "Bohemian", "occasion": "Casual"},
    "ethnic": {"style": "Traditional", "category": "Ethnic"},
    "western": {"style": "Contemporary", "category": "Dresses"},
    "red carpet": {"style": "Royal", "occasion": "Party", "category": "Dresses"},
    "diwali": {"style": "Traditional", "occasion": "Festive"},
}

COLORS = [
    "maroon", "crimson", "red", "pink", "rose", "blush",
    "lavender", "purple", "lilac", "violet",
    "blue", "sky", "navy", "indigo", "teal", "turquoise",
    "green", "emerald", "mint", "olive", "sage",
    "gold", "yellow", "mustard", "amber",
    "black", "ivory", "white", "cream", "beige", "silver",
]

COLOR_SYNONYMS = {
    "crimson": "Maroon",
    "burgundy": "Maroon",
    "wine": "Maroon",
    "blush": "Pink",
    "rose": "Pink",
    "lilac": "Purple",
    "lavender": "Purple",
    "violet": "Purple",
    "sky": "Blue",
    "turquoise": "Blue",
    "sage": "Green",
    "mint": "Green",
    "cream": "Ivory",
    "beige": "Ivory",
}

OCCASIONS = ["Wedding", "Party", "Festive", "Formal", "Casual"]
STYLES = ["Traditional", "Contemporary", "Minimalist", "Royal", "Bohemian"]
CATEGORIES = ["Dresses", "Ethnic", "Menswear", "Outerwear", "Footwear", "Accessories"]

SUB_CATEGORY_MAP = {
    "lehenga": ("Ethnic", "lehenga"),
    "saree": ("Ethnic", "saree"),
    "anarkali": ("Ethnic", "anarkali"),
    "kurta": ("Ethnic", "kurta"),
    "sherwani": ("Menswear", "sherwani"),
    "tuxedo": ("Menswear", "blazer"),
    "trench": ("Outerwear", "coat"),
    "coat": ("Outerwear", "coat"),
    "jacket": ("Outerwear", "jacket"),
    "denim": ("Outerwear", "jacket"),
    "gown": ("Dresses", "gown"),
    "dress": ("Dresses", "dress"),
    "slip": ("Dresses", "dress"),
    "midi": ("Dresses", "dress"),
    "maxi": ("Dresses", "dress"),
    "blazer": ("Menswear", "blazer"),
    "suit": ("Dresses", "suit"),
    "heels": ("Footwear", "heels"),
    "sandals": ("Footwear", "sandals"),
    "oxford": ("Footwear", "shoes"),
    "shoes": ("Footwear", "shoes"),
    "jutti": ("Footwear", "shoes"),
    "mojari": ("Footwear", "shoes"),
    "earrings": ("Accessories", "jewelry"),
    "choker": ("Accessories", "jewelry"),
    "jewelry": ("Accessories", "jewelry"),
    "watch": ("Accessories", "watch"),
    "stole": ("Accessories", "dupatta"),
    "dupatta": ("Accessories", "dupatta"),
    "clutch": ("Accessories", "clutch"),
    "potli": ("Accessories", "clutch"),
    "bag": ("Accessories", "clutch"),
}

ATTRIBUTES = [
    "embroidered", "embroidery", "sequin", "sequins", "floral", "stripes",
    "striped", "cape", "silk", "velvet", "organza", "chiffon", "cotton",
    "zari", "mirror", "sleeveless", "full-sleeve", "belt", "pocket", "pockets",
    "tailored", "pleated", "minimal",
]

SIZE_TOKENS = ["XS", "S", "M", "L", "XL", "XXL"]


def analyze_query(raw_query: str) -> StructuredQueryIntent:
    """
    AMMR Query Analysis & Semantic Decomposition:
    - Converts natural-language & colloquial text into structured constraints.
    - Extracts budgets and negations ('no stripes', 'not red', 'without sequins').
    """
    intent = StructuredQueryIntent(raw_query=raw_query or "")
    if not raw_query or not raw_query.strip():
        return intent

    text = raw_query.lower().strip()

    # 1. Extract negation spans first (e.g., "no stripes", "without embroidery", "not red")
    neg_patterns = [
        r"(?:no|without|not|avoid|exclude|minus)\s+([a-z-]+(?:\s+[a-z-]+)?)",
    ]
    cleaned_text = text
    for pat in neg_patterns:
        for match in re.finditer(pat, text):
            phrase = match.group(1).strip()
            words = phrase.split()
            for w in words:
                if w in COLORS:
                    norm = COLOR_SYNONYMS.get(w, w.capitalize())
                    if norm not in intent.negated_colors:
                        intent.negated_colors.append(norm)
                elif w in ATTRIBUTES or len(w) > 3:
                    stem = w.rstrip("s")
                    if stem not in intent.negated_attributes:
                        intent.negated_attributes.append(stem)
            cleaned_text = cleaned_text.replace(match.group(0), " ")

    # 2. Extract budget constraints ("under 3000", "below ₹4,500", "max 3500", "2000-5000")
    range_match = re.search(
        r"(?:between\s+)?₹?\s*(\d{3,5})\s*(?:-|to|and)\s*₹?\s*(\d{3,5})", cleaned_text
    )
    if range_match:
        intent.min_budget = float(range_match.group(1))
        intent.max_budget = float(range_match.group(2))
    else:
        max_match = re.search(
            r"(?:under|below|less\s+than|max|upto|up\s+to|budget)\s*₹?\s*(\d{3,5})",
            cleaned_text,
        )
        if max_match:
            intent.max_budget = float(max_match.group(1))
        min_match = re.search(r"(?:above|over|min|at\s+least)\s*₹?\s*(\d{3,5})", cleaned_text)
        if min_match:
            intent.min_budget = float(min_match.group(1))

    # 3. Colloquial / vibe mapping (AMMR: "give me Bridgerton vibes" -> style:Royal)
    for phrase, mapping in COLLOQUIAL_VIBE_MAP.items():
        if phrase in cleaned_text:
            intent.mapped_colloquialisms[phrase] = ", ".join(
                f"{k}:{v}" for k, v in mapping.items()
            )
            if "style" in mapping and not intent.style:
                intent.style = mapping["style"]
            if "occasion" in mapping and not intent.occasion:
                intent.occasion = mapping["occasion"]
            if "category" in mapping and not intent.category:
                intent.category = mapping["category"]
            if "color" in mapping and not intent.color:
                intent.color = mapping["color"]
            if "attribute" in mapping:
                intent.desired_attributes.append(mapping["attribute"])

    # 4. Direct Occasion / Style / Category detection
    for occ in OCCASIONS:
        if occ.lower() in cleaned_text:
            intent.occasion = occ
            break

    for st in STYLES:
        if st.lower() in cleaned_text:
            intent.style = st
            break

    for cat in CATEGORIES:
        if cat.lower() in cleaned_text:
            intent.category = cat
            break

    for sub_kw, (cat, norm_kw) in SUB_CATEGORY_MAP.items():
        if re.search(rf"\b{re.escape(sub_kw)}s?\b", cleaned_text):
            if not intent.category:
                intent.category = cat
            intent.keywords.append(norm_kw)

    # 5. Color detection (excluding negated colors)
    for col in COLORS:
        if re.search(rf"\b{re.escape(col)}\b", cleaned_text):
            norm = COLOR_SYNONYMS.get(col, col.capitalize())
            if norm not in intent.negated_colors:
                intent.color = norm
                break

    # 6. Explicit size token ("size M", "in L")
    size_match = re.search(r"\bsize\s+(xs|s|m|l|xl|xxl)\b", cleaned_text)
    if size_match:
        intent.size = size_match.group(1).upper()

    # 7. Desired attribute tokens
    for attr in ATTRIBUTES:
        if re.search(rf"\b{re.escape(attr)}\b", cleaned_text):
            stem = attr.rstrip("s")
            if stem not in intent.negated_attributes and stem not in intent.desired_attributes:
                intent.desired_attributes.append(stem)

    # 8. Remaining informative keywords for text scoring
    stopwords = {
        "with", "for", "and", "the", "this", "that", "like", "more", "but",
        "change", "make", "give", "want", "need", "find", "looking", "wear",
        "outfit", "under", "below", "above", "price", "budget", "size", "color",
        "vibes", "vibe", "something", "same", "style", "please", "darker", "lighter",
    }
    tokens = re.findall(r"[a-z]{3,}", cleaned_text)
    for tok in tokens:
        if tok not in stopwords and tok not in intent.keywords:
            intent.keywords.append(tok)

    return intent
