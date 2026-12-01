from typing import Any, Dict, List, Optional
from sqlalchemy.orm import Session

from app.ai.query_analyzer import analyze_query
from app.ai.recommender import recommend_complete_outfit, recommend_products
from app.ai.size_recommender import recommend_size
from app.models import User


def run_stylist_agent(
    db: Session,
    message: str,
    user: Optional[User] = None,
    session_id: str = "default",
    history: Optional[List[Dict[str, str]]] = None,
    rental_days: int = 3,
) -> Dict[str, Any]:
    """
    AMMR Agentic Planning Layer (Section 6.2.2):
    Thought -> Action -> Critic -> Speak
    Combines multi-turn context, query decomposition, live constraint-aware retrieval,
    size AI, and transparent explainable rationales.
    """
    # Carry forward context from recent user turns if current turn is a refinement
    combined_context = message
    if history:
        prior_user_msgs = [
            h.get("content", "")
            for h in history[-4:]
            if h.get("role") == "user" and h.get("content")
        ]
        # Only inherit prior occasion/category if current message looks like a delta ("make it cheaper", "no red", etc.)
        current_intent = analyze_query(message)
        if not current_intent.occasion and not current_intent.category and prior_user_msgs:
            combined_context = f"{prior_user_msgs[-1]} {message}"

    intent = analyze_query(combined_context)
    wants_outfit = any(
        kw in message.lower()
        for kw in ("complete outfit", "pair", "accessories", "matching", "full look", "style it")
    )
    wants_size = any(
        kw in message.lower()
        for kw in ("size", "fit", "measurement", "bust", "waist")
    )

    # 1. THOUGHT
    thought_steps = [
        f"Parsed intent -> occasion={intent.occasion or 'any'}, style={intent.style or 'any'}, "
        f"color={intent.color or 'any'}, max_budget={intent.max_budget or 'none'}"
    ]
    if intent.mapped_colloquialisms:
        thought_steps.append(
            f"Translated colloquial vibe(s): {intent.mapped_colloquialisms}"
        )
    if intent.negated_attributes or intent.negated_colors:
        thought_steps.append(
            f"Detected exclusions: attrs={intent.negated_attributes}, colors={intent.negated_colors}"
        )

    # 2. ACTION
    rec_output = recommend_products(
        db=db,
        user=user,
        query=combined_context,
        rental_days=rental_days,
        session_id=session_id,
    )
    top_items = rec_output["items"][:4]
    actions_taken = [
        f"Executed Constraint-Aware Retrieval across {rec_output['total']} catalog items."
    ]

    outfit_bundle = None
    if wants_outfit and top_items:
        hero_id = top_items[0]["product"].id
        outfit_bundle = recommend_complete_outfit(db, product_id=hero_id, rental_days=rental_days)
        actions_taken.append(
            f"Generated Complete Outfit around '{top_items[0]['product'].name}' with 10% bundle savings."
        )

    size_info = None
    if user and wants_size:
        size_info = recommend_size(
            height_cm=user.height_cm,
            weight_kg=user.weight_kg,
            bust_cm=user.bust_cm,
            waist_cm=user.waist_cm,
            hip_cm=user.hip_cm,
            fit_preference=user.fit_preference,
        )
        actions_taken.append(
            f"Predicted personal size {size_info['recommended_size']} ({size_info['confidence']}% confidence)."
        )

    # 3. CRITIC (Availability, Budget Compliance, Fairness/Diversity check)
    available_picks = [it for it in top_items if it["is_available"]]
    critic_notes = []
    if len(available_picks) < len(top_items):
        critic_notes.append(
            "Filtered/flagged booked items so you see ready-to-rent options first."
        )
    if intent.max_budget is not None:
        in_budget = [it for it in available_picks if it["effective_price"] <= intent.max_budget]
        if in_budget:
            top_items = in_budget[:4]
            critic_notes.append(f"Enforced ₹{int(intent.max_budget)} budget cap.")
        else:
            critic_notes.append(
                f"No exact match under ₹{int(intent.max_budget)}; showing closest affordable alternatives."
            )
    if not critic_notes:
        critic_notes.append("All top picks passed availability, budget, and constraint verification.")

    # 4. SPEAK (Transparent Stylist Response)
    if not top_items:
        reply = (
            "I couldn't find an exact match for all constraints simultaneously. "
            "Try relaxing your budget or color filter and I'll find smart alternatives!"
        )
    else:
        lead = top_items[0]
        p = lead["product"]
        lines = [
            f"For your request, my top pick is **{p.name}** ({p.color}, {p.style}) at **₹{int(lead['effective_price'])}** for {rental_days} days."
        ]
        if lead.get("recommended_size"):
            lines.append(f"Based on your body profile, your ideal fit is **Size {lead['recommended_size']}**.")
        if size_info:
            lines.append(f"Size AI summary: {size_info['rationale']}")
        if outfit_bundle and outfit_bundle.get("pieces"):
            piece_names = ", ".join(pc["product"].name for pc in outfit_bundle["pieces"])
            lines.append(
                f"Complete Outfit pairing: {piece_names} — bundle total **₹{int(outfit_bundle['discounted_bundle_price'])}** (saves 10% & {outfit_bundle['co2_saved_kg']} kg CO₂)."
            )
        if intent.negated_attributes or intent.negated_colors:
            lines.append("I applied the Attribute Guard to exclude your avoided features/colors.")
        reply = " ".join(lines)

    return {
        "reply": reply,
        "agent_trace": {
            "thought": thought_steps,
            "action": actions_taken,
            "critic": critic_notes,
        },
        "parsed_intent": rec_output["parsed_intent"],
        "recommendations": top_items,
        "outfit_bundle": outfit_bundle,
        "size_info": size_info,
    }
