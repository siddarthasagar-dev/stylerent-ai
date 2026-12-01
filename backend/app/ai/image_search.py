import io
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from app.ai.query_analyzer import analyze_query
from app.config import BASE_DIR

# Cache of precomputed visual embeddings keyed by image_url for 3500+ item scale
_PRODUCT_VISUAL_CACHE: Dict[str, Dict[str, np.ndarray]] = {}


def extract_visual_features(image_source: Any) -> Dict[str, np.ndarray]:
    """
    Extract disentangled visual representation v = [color_hist || silhouette_grid || texture_grid]
    inspired by AMMR Slice-wise Disentangled Sub-Spaces (Section 5.2 / 6.2).
    """
    if isinstance(image_source, (str, Path)):
        img = Image.open(image_source).convert("RGB")
    elif isinstance(image_source, bytes):
        img = Image.open(io.BytesIO(image_source)).convert("RGB")
    elif isinstance(image_source, Image.Image):
        img = image_source.convert("RGB")
    else:
        raise ValueError("Unsupported image source")

    img_resized = img.resize((96, 128), Image.Resampling.BILINEAR)
    rgb = np.asarray(img_resized, dtype=np.float32) / 255.0

    # Foreground mask (ignore near-white studio background so garment pixels dominate)
    brightness = np.mean(rgb, axis=2)
    fg_mask = brightness < 0.94
    if np.sum(fg_mask) < 50:
        fg_mask = np.ones_like(brightness, dtype=bool)

    # 1. Color Subspace (HSV Histogram on foreground pixels)
    hsv_img = img_resized.convert("HSV")
    hsv = np.asarray(hsv_img, dtype=np.float32)
    h_vals = hsv[:, :, 0][fg_mask]
    s_vals = hsv[:, :, 1][fg_mask]
    v_vals = hsv[:, :, 2][fg_mask]

    h_hist, _ = np.histogram(h_vals, bins=18, range=(0, 256))
    s_hist, _ = np.histogram(s_vals, bins=6, range=(0, 256))
    v_hist, _ = np.histogram(v_vals, bins=6, range=(0, 256))
    color_vec = np.concatenate([h_hist, s_hist, v_hist]).astype(np.float32)
    color_vec /= (np.linalg.norm(color_vec) + 1e-6)

    # 2. Silhouette / Spatial Subspace (4x4 grid foreground occupancy + grayscale shape)
    gray = np.mean(rgb, axis=2)
    sil_feats = []
    tex_feats = []
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    grad_mag = np.sqrt(gx ** 2 + gy ** 2)

    h_step, w_step = 128 // 4, 96 // 4
    for r in range(4):
        for c in range(4):
            r0, r1 = r * h_step, (r + 1) * h_step
            c0, c1 = c * w_step, (c + 1) * w_step
            occ = float(np.mean(fg_mask[r0:r1, c0:c1]))
            mean_v = float(np.mean(gray[r0:r1, c0:c1]))
            sil_feats.extend([occ, 1.0 - mean_v])
            tex_feats.append(float(np.mean(grad_mag[r0:r1, c0:c1])))

    sil_vec = np.array(sil_feats, dtype=np.float32)
    sil_vec /= (np.linalg.norm(sil_vec) + 1e-6)

    tex_vec = np.array(tex_feats, dtype=np.float32)
    tex_vec /= (np.linalg.norm(tex_vec) + 1e-6)

    return {
        "color": color_vec,
        "silhouette": sil_vec,
        "texture": tex_vec,
    }


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.dot(a, b) / ((np.linalg.norm(a) * np.linalg.norm(b)) + 1e-6))


def get_product_visual_features(product_id: int, image_url: str) -> Optional[Dict[str, np.ndarray]]:
    if image_url in _PRODUCT_VISUAL_CACHE:
        return _PRODUCT_VISUAL_CACHE[image_url]

    rel = image_url.lstrip("/")
    img_path = BASE_DIR / rel
    if not img_path.exists():
        return None
    feats = extract_visual_features(img_path)
    _PRODUCT_VISUAL_CACHE[image_url] = feats
    return feats


def clear_visual_cache() -> None:
    _PRODUCT_VISUAL_CACHE.clear()


def search_by_image_and_text(
    image_bytes: bytes,
    products: List[Any],
    text_delta: str = "",
    availability_fn=None,
    top_k: int = 8,
) -> Dict[str, Any]:
    """
    AMMR Mixed-Modality Visual Search:
    - Extracts query visual features v = [color, silhouette, texture]
    - Parses optional text_delta ('in emerald green', 'under 3000', 'no sequins')
    - Dynamically re-weights visual subspaces (e.g., if user changes color, silhouette & texture
      dominate visual similarity while Attribute Guard enforces the new color & budget constraints).
    """
    query_feats = extract_visual_features(image_bytes)
    intent = analyze_query(text_delta)

    # Dynamic slice weighting g_theta(v, t):
    # If text specifies a target color or "darker"/"lighter", de-emphasize anchor color
    # and emphasize silhouette & texture!
    color_override = bool(intent.color or intent.negated_colors or "darker" in text_delta.lower() or "lighter" in text_delta.lower())
    w_color = 0.15 if color_override else 0.50
    w_sil = 0.55 if color_override else 0.30
    w_tex = 0.30 if color_override else 0.20

    scored: List[Tuple[float, Any, Dict[str, Any]]] = []
    for p in products:
        p_feats = get_product_visual_features(p.id, p.image_url)
        if p_feats is None:
            continue

        c_sim = _cosine(query_feats["color"], p_feats["color"])
        s_sim = _cosine(query_feats["silhouette"], p_feats["silhouette"])
        t_sim = _cosine(query_feats["texture"], p_feats["texture"])

        visual_score = w_color * c_sim + w_sil * s_sim + w_tex * t_sim

        # AMMR Attribute Guard & Composition adjustments
        guard_bonus = 0.0
        matched = [f"Visual match ({int(visual_score * 100)}%)"]
        warnings = []

        if intent.color:
            if p.color.lower() == intent.color.lower():
                guard_bonus += 0.35
                matched.append(f"Refined color: {p.color}")
            else:
                guard_bonus -= 0.18

        if intent.negated_colors and p.color in intent.negated_colors:
            guard_bonus -= 0.45
            warnings.append(f"Excluded color: {p.color}")

        if intent.occasion:
            if p.occasion.lower() == intent.occasion.lower():
                guard_bonus += 0.15
                matched.append(f"Occasion: {p.occasion}")

        if intent.category and p.category.lower() == intent.category.lower():
            guard_bonus += 0.15
            matched.append(f"Category: {p.category}")

        if intent.style and p.style.lower() == intent.style.lower():
            guard_bonus += 0.12
            matched.append(f"Style: {p.style}")

        if intent.max_budget is not None:
            if p.rental_price_3d <= intent.max_budget:
                guard_bonus += 0.12
                matched.append(f"Within ₹{int(intent.max_budget)} budget")
            else:
                guard_bonus -= 0.35
                warnings.append(f"Over ₹{int(intent.max_budget)} budget")

        # Negation check against product attributes & text
        p_blob = f"{p.name} {p.description} {p.fabric} {' '.join((p.attributes or {}).values())}".lower()
        for neg in intent.negated_attributes:
            if neg in p_blob:
                guard_bonus -= 0.40
                warnings.append(f"Contains excluded '{neg}'")

        for pos in intent.desired_attributes:
            if pos in p_blob:
                guard_bonus += 0.12
                matched.append(f"Has {pos}")

        is_avail = availability_fn(p) if availability_fn else True
        if not is_avail:
            guard_bonus -= 0.25
            warnings.append("Currently booked on selected dates")

        final_score = round(max(0.0, min(1.0, visual_score + guard_bonus)), 4)

        rationale_parts = [
            f"Visual similarity {int(visual_score * 100)}% (silhouette {int(s_sim * 100)}%, palette {int(c_sim * 100)}%)"
        ]
        if text_delta.strip():
            rationale_parts.append(f"composed with refinement \"{text_delta.strip()}\"")
        if matched[1:]:
            rationale_parts.append("matched " + ", ".join(matched[1:]))

        scored.append(
            (
                final_score,
                p,
                {
                    "score": final_score,
                    "is_available": is_avail,
                    "matched_constraints": matched,
                    "warnings": warnings,
                    "rationale": "; ".join(rationale_parts) + ".",
                },
            )
        )

    scored.sort(key=lambda item: item[0], reverse=True)
    return {
        "parsed_intent": {
            "color": intent.color,
            "occasion": intent.occasion,
            "style": intent.style,
            "category": intent.category,
            "max_budget": intent.max_budget,
            "negated_attributes": intent.negated_attributes,
            "negated_colors": intent.negated_colors,
            "mapped_colloquialisms": intent.mapped_colloquialisms,
        },
        "subspace_weights": {"color": w_color, "silhouette": w_sil, "texture": w_tex},
        "results": scored[:top_k],
    }
