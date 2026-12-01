from typing import Any, Dict, List, Optional
import numpy as np

# Standard fashion rental body-measurement centroids per size (cm / kg)
SIZE_CHART: List[Dict[str, Any]] = [
    {"size": "XS", "bust": 80.0, "waist": 63.0, "hip": 88.0, "height": 157.0, "weight": 48.0},
    {"size": "S",  "bust": 84.0, "waist": 67.5, "hip": 92.0, "height": 161.0, "weight": 53.0},
    {"size": "M",  "bust": 88.5, "waist": 72.5, "hip": 96.5, "height": 165.0, "weight": 59.0},
    {"size": "L",  "bust": 94.0, "waist": 78.5, "hip": 102.0, "height": 168.0, "weight": 66.0},
    {"size": "XL", "bust": 100.0, "waist": 85.0, "hip": 108.0, "height": 170.0, "weight": 74.0},
    {"size": "XXL","bust": 107.0, "waist": 92.5, "hip": 115.0, "height": 172.0, "weight": 83.0},
]

# Feature importance weights (bust, waist, hip dominate garment fit)
FEATURE_WEIGHTS = np.array([1.35, 1.45, 1.30, 0.35, 0.55], dtype=float)
FEATURE_SCALES = np.array([6.0, 6.0, 6.0, 8.0, 8.0], dtype=float)


def recommend_size(
    height_cm: float,
    weight_kg: float,
    bust_cm: float,
    waist_cm: float,
    hip_cm: float,
    fit_preference: str = "regular",
    available_sizes: Optional[List[str]] = None,
    garment_fit: str = "regular",
    product_fit_bias: float = 0.0,
) -> Dict[str, Any]:
    """
    AI-Based Size Recommendation using weighted Gaussian RBF kernel over body measurements,
    adjusted by user fit preference, garment cut (slim/regular/flowy), and review fit bias.
    """
    # Apply subtle adjustment for fit preference and garment cut / review feedback
    # Positive delta biases toward a slightly roomier size; negative toward snugger.
    pref_offset = {"slim": -1.5, "regular": 0.0, "relaxed": 2.0}.get(
        (fit_preference or "regular").lower(), 0.0
    )
    garment_offset = {"slim": 1.8, "tailored": 1.2, "regular": 0.0, "flowy": -1.2, "relaxed": -1.0}.get(
        (garment_fit or "regular").lower(), 0.0
    )
    total_cm_shift = pref_offset + garment_offset + (product_fit_bias * 2.0)

    user_vec = np.array(
        [
            bust_cm + total_cm_shift,
            waist_cm + total_cm_shift,
            hip_cm + total_cm_shift,
            height_cm,
            weight_kg,
        ],
        dtype=float,
    )

    scores: Dict[str, float] = {}
    for row in SIZE_CHART:
        centroid = np.array(
            [row["bust"], row["waist"], row["hip"], row["height"], row["weight"]],
            dtype=float,
        )
        diff = (user_vec - centroid) / FEATURE_SCALES
        dist_sq = float(np.sum(FEATURE_WEIGHTS * (diff ** 2)))
        scores[row["size"]] = float(np.exp(-0.5 * dist_sq))

    total = sum(scores.values()) or 1.0
    probs = {sz: round((val / total) * 100.0, 1) for sz, val in scores.items()}

    # Filter to sizes actually carried by the garment if specified
    candidate_sizes = [
        sz for sz in [r["size"] for r in SIZE_CHART]
        if not available_sizes or sz in available_sizes
    ]
    if not candidate_sizes:
        candidate_sizes = [r["size"] for r in SIZE_CHART]

    best_size = max(candidate_sizes, key=lambda sz: probs.get(sz, 0.0))
    confidence = min(98.5, max(58.0, probs[best_size] + 32.0))

    # Build human-readable rationale
    notes = [
        f"Bust {bust_cm:.0f}cm, Waist {waist_cm:.0f}cm, Hip {hip_cm:.0f}cm align closest with size {best_size}."
    ]
    if fit_preference and fit_preference != "regular":
        notes.append(f"Adjusted for your {fit_preference} fit preference.")
    if garment_fit and garment_fit != "regular":
        notes.append(f"Accounts for this garment's {garment_fit} cut.")
    if abs(product_fit_bias) >= 0.25:
        direction = "runs slightly small" if product_fit_bias > 0 else "runs slightly relaxed"
        notes.append(f"Past renter reviews indicate this item {direction}.")

    return {
        "recommended_size": best_size,
        "confidence": round(confidence, 1),
        "size_probabilities": probs,
        "rationale": " ".join(notes),
        "size_chart": SIZE_CHART,
    }
