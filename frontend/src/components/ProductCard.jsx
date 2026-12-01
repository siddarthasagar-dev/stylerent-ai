import React from "react";
import {
  Heart,
  Layers,
  RefreshCw,
  Star,
  ThumbsDown,
} from "lucide-react";

export default function ProductCard({
  item,
  rentalDays = 3,
  isWishlisted = false,
  onToggleWishlist,
  onBook,
  onViewOutfit,
  onViewAlternatives,
  onViewDetail,
  onDislike,
}) {
  const p = item.product || item;
  const price = item.effective_price ?? p.rental_price_3d;
  const isAvailable = item.is_available !== undefined ? item.is_available : true;
  const recSize = item.recommended_size;

  return (
    <div className="product-card">
      <div className="product-img-wrap" onClick={() => onViewDetail(p)}>
        <img src={p.image_url} alt={p.name} loading="lazy" />
        <button
          className={`card-icon-btn ${isWishlisted ? "liked" : ""}`}
          title={isWishlisted ? "Remove from wishlist" : "Save to wishlist"}
          onClick={(e) => {
            e.stopPropagation();
            onToggleWishlist(p.id);
          }}
        >
          <Heart size={15} fill={isWishlisted ? "currentColor" : "none"} />
        </button>
        {onDislike && (
          <button
            className="card-icon-btn"
            style={{ top: 10, left: 10, right: "auto" }}
            title="AMMR Dual Memory: Less like this"
            onClick={(e) => {
              e.stopPropagation();
              onDislike(p.id);
            }}
          >
            <ThumbsDown size={13} />
          </button>
        )}
        <span className={`badge-avail ${isAvailable ? "ok" : "booked"}`}>
          {isAvailable ? "Available" : "Booked"}
        </span>
      </div>

      <div className="product-body">
        <h4 className="product-name" onClick={() => onViewDetail(p)}>
          {p.name}
        </h4>

        <div className="product-meta">
          <Star size={13} fill="#F4B400" color="#F4B400" />
          <strong>{p.rating}</strong>
          <span>({p.review_count})</span>
          <span>•</span>
          <span>{p.brand}</span>
        </div>

        <div className="product-price">
          ₹ {Number(price).toLocaleString("en-IN")}{" "}
          <span>/ {rentalDays} days</span>
        </div>

        <div className="tag-row">
          <span className="mini-pill">{p.occasion}</span>
          <span className="mini-pill">{p.color}</span>
          {recSize && <span className="mini-pill size-ai">AI Size: {recSize}</span>}
        </div>

        {item.rationale && (
          <p className="rationale-text" title={item.rationale}>
            {item.rationale.length > 96
              ? item.rationale.slice(0, 96) + "…"
              : item.rationale}
          </p>
        )}

        <div style={{ marginTop: "auto", display: "flex", flexDirection: "column", gap: 6 }}>
          {isAvailable ? (
            <button className="btn-primary" onClick={() => onBook(p, recSize)}>
              Book Now
            </button>
          ) : (
            <button
              className="btn-soft"
              style={{ justifyContent: "center" }}
              onClick={() => onViewAlternatives(p)}
            >
              <RefreshCw size={13} /> Find Smart Alternatives
            </button>
          )}
          <div style={{ display: "flex", gap: 6 }}>
            {!p.is_accessory && onViewOutfit && (
              <button
                className="btn-outline"
                style={{ flex: 1, fontSize: 11.5, padding: "6px 8px" }}
                onClick={() => onViewOutfit(p.id)}
              >
                <Layers size={12} /> Style Outfit
              </button>
            )}
            {onViewAlternatives && isAvailable && (
              <button
                className="btn-outline"
                style={{ flex: 1, fontSize: 11.5, padding: "6px 8px" }}
                onClick={() => onViewAlternatives(p)}
              >
                <RefreshCw size={12} /> Similar
              </button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
