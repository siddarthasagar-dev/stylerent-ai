import React, { useEffect, useState } from "react";
import {
  Calendar,
  Camera,
  CheckCircle2,
  Leaf,
  RefreshCw,
  Ruler,
  Sparkles,
  Star,
  Upload,
  X,
} from "lucide-react";
import { api } from "../api";

export function ModalShell({ title, onClose, children, maxWidth = 760 }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal-panel"
        style={{ maxWidth }}
        onClick={(e) => e.stopPropagation()}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            marginBottom: 16,
            paddingBottom: 12,
            borderBottom: "1px solid var(--border-light)",
          }}
        >
          <h3 style={{ margin: 0, fontSize: 18, color: "var(--text-navy)" }}>
            {title}
          </h3>
          <button className="btn-outline" onClick={onClose} style={{ padding: 6 }}>
            <X size={16} />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function BookingModal({
  product,
  defaultSize,
  defaultDays = 3,
  user,
  onClose,
  onBooked,
  onOpenAlternatives,
  onOpenAuth,
}) {
  const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
  const [size, setSize] = useState(
    defaultSize && product.available_sizes?.includes(defaultSize)
      ? defaultSize
      : product.available_sizes?.[0] || "M"
  );
  const [startDate, setStartDate] = useState(tomorrow);
  const [durationDays, setDurationDays] = useState(defaultDays);
  const [note, setNote] = useState(product.occasion || "");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const calcPrice = () => {
    if (durationDays <= 3) {
      const f = durationDays === 1 ? 0.72 : durationDays === 2 ? 0.86 : 1.0;
      return Math.round(product.rental_price_3d * f);
    }
    return Math.round(product.rental_price_3d * (1 + (durationDays - 3) * 0.25));
  };

  const handleConfirm = async () => {
    if (!user) {
      onOpenAuth();
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await api.createBooking({
        product_id: product.id,
        size,
        start_date: startDate,
        duration_days: Number(durationDays),
        occasion_note: note,
      });
      onBooked(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ModalShell title={`Rental Booking — ${product.name}`} onClose={onClose} maxWidth={560}>
      <div style={{ display: "flex", gap: 16, marginBottom: 16 }}>
        <img
          src={product.image_url}
          alt={product.name}
          style={{
            width: 110,
            height: 145,
            objectFit: "contain",
            background: "#f9f5f3",
            borderRadius: 12,
            border: "1px solid var(--border-light)",
          }}
        />
        <div style={{ flex: 1 }}>
          <div style={{ fontWeight: 700, fontSize: 16 }}>{product.name}</div>
          <div style={{ fontSize: 12.5, color: "var(--text-muted)", margin: "4px 0" }}>
            {product.brand} • {product.fabric} • {product.occasion}
          </div>
          <div style={{ fontSize: 13, color: "#16794b", fontWeight: 600, marginTop: 6 }}>
            <Leaf size={13} style={{ verticalAlign: "middle", marginRight: 4 }} />
            Reusing this item saves ~{product.sustainability_co2_saved_kg} kg CO₂ vs buying new
          </div>
        </div>
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12, marginBottom: 14 }}>
        <div className="filter-field">
          <label>Select Size</label>
          <select value={size} onChange={(e) => setSize(e.target.value)}>
            {(product.available_sizes || ["M"]).map((s) => (
              <option key={s} value={s}>
                {s} {s === defaultSize ? "(AI Recommended)" : ""}
              </option>
            ))}
          </select>
        </div>
        <div className="filter-field">
          <label>Rental Duration</label>
          <select
            value={durationDays}
            onChange={(e) => setDurationDays(Number(e.target.value))}
          >
            <option value={1}>1 day</option>
            <option value={2}>2 days</option>
            <option value={3}>3 days</option>
            <option value={5}>5 days</option>
            <option value={7}>7 days</option>
          </select>
        </div>
        <div className="filter-field">
          <label>Start Date</label>
          <input
            type="date"
            value={startDate}
            min={tomorrow}
            onChange={(e) => setStartDate(e.target.value)}
          />
        </div>
        <div className="filter-field">
          <label>Occasion Note</label>
          <input
            type="text"
            value={note}
            onChange={(e) => setNote(e.target.value)}
            placeholder="e.g. Reception evening"
          />
        </div>
      </div>

      <div
        style={{
          background: "#f9f6f8",
          borderRadius: 12,
          padding: 12,
          marginBottom: 14,
          fontSize: 13,
        }}
      >
        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
          <span>Rental Fee ({durationDays} days)</span>
          <strong>₹ {calcPrice().toLocaleString("en-IN")}</strong>
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", color: "var(--text-muted)" }}>
          <span>Refundable Security Deposit</span>
          <span>₹ {Number(product.deposit_amount).toLocaleString("en-IN")}</span>
        </div>
      </div>

      {error && (
        <div
          style={{
            background: "#fff0f2",
            border: "1px solid #f7c7cf",
            color: "#a81d34",
            borderRadius: 12,
            padding: 12,
            marginBottom: 14,
            fontSize: 13,
          }}
        >
          <div style={{ fontWeight: 600, marginBottom: 6 }}>{error}</div>
          <button
            className="btn-soft"
            onClick={() => {
              onClose();
              onOpenAlternatives(product);
            }}
          >
            <RefreshCw size={13} /> View Smart Available Alternatives
          </button>
        </div>
      )}

      <div style={{ display: "flex", justifyContent: "flex-end", gap: 10 }}>
        <button className="btn-outline" onClick={onClose}>
          Cancel
        </button>
        <button className="btn-primary" onClick={handleConfirm} disabled={loading}>
          <Calendar size={14} />
          {loading ? "Checking Availability..." : user ? "Confirm Rental Booking" : "Sign In to Book"}
        </button>
      </div>
    </ModalShell>
  );
}

export function ImageSearchModal({ onClose, onBook, rentalDays = 3 }) {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState("");
  const [textDelta, setTextDelta] = useState("");
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [error, setError] = useState("");

  const handleFileChange = (f) => {
    if (!f) return;
    setFile(f);
    setPreview(URL.createObjectURL(f));
  };

  // Generate an in-browser sample swatch PNG so users can test immediately even without local files
  const useSampleSwatch = (label, rgb, deltaHint) => {
    const canvas = document.createElement("canvas");
    canvas.width = 160;
    canvas.height = 200;
    const ctx = canvas.getContext("2d");
    ctx.fillStyle = "#f9f5f3";
    ctx.fillRect(0, 0, 160, 200);
    ctx.fillStyle = rgb;
    ctx.beginPath();
    ctx.moveTo(55, 35);
    ctx.lineTo(105, 35);
    ctx.lineTo(135, 175);
    ctx.lineTo(25, 175);
    ctx.closePath();
    ctx.fill();
    canvas.toBlob((blob) => {
      const f = new File([blob], `${label}.png`, { type: "image/png" });
      handleFileChange(f);
      if (!textDelta && deltaHint) setTextDelta(deltaHint);
    });
  };

  const runSearch = async () => {
    if (!file) {
      setError("Please upload an image or pick a sample reference look first.");
      return;
    }
    setLoading(true);
    setError("");
    try {
      const res = await api.imageSearch(file, textDelta, rentalDays);
      setResults(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <ModalShell
      title="Image-Based & AMMR Mixed-Modality Fashion Search"
      onClose={onClose}
      maxWidth={840}
    >
      <p style={{ marginTop: 0, fontSize: 13, color: "var(--text-muted)" }}>
        Upload a fashion inspiration image and optionally add a{" "}
        <strong>Mixed-Modality Text Refinement</strong> (e.g.,{" "}
        <em>"same silhouette, in green, under 3500, no sequins"</em>).
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "220px 1fr",
          gap: 16,
          marginBottom: 16,
          alignItems: "start",
        }}
      >
        <label
          style={{
            border: "2px dashed #e2cad3",
            borderRadius: 14,
            height: 210,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            justifyContent: "center",
            cursor: "pointer",
            background: "#fcf7f9",
            overflow: "hidden",
            textAlign: "center",
            padding: 10,
          }}
        >
          {preview ? (
            <img
              src={preview}
              alt="Query"
              style={{ width: "100%", height: "100%", objectFit: "contain" }}
            />
          ) : (
            <>
              <Upload size={24} color="var(--accent-pink)" />
              <div style={{ fontSize: 12.5, fontWeight: 600, marginTop: 8 }}>
                Click to upload photo
              </div>
              <div style={{ fontSize: 11, color: "var(--text-muted)" }}>
                PNG / JPG dress or outfit
              </div>
            </>
          )}
          <input
            type="file"
            accept="image/*"
            hidden
            onChange={(e) => handleFileChange(e.target.files?.[0])}
          />
        </label>

        <div>
          <div className="filter-field" style={{ marginBottom: 10 }}>
            <label>Mixed-Modality Text Refinement (Optional)</label>
            <input
              type="text"
              value={textDelta}
              onChange={(e) => setTextDelta(e.target.value)}
              placeholder='e.g. "More like this, but in emerald green under 3500, no sequins"'
            />
          </div>

          <div style={{ fontSize: 11.5, color: "var(--text-muted)", marginBottom: 6 }}>
            Quick test samples:
          </div>
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, marginBottom: 14 }}>
            <button
              className="btn-outline"
              onClick={() => useSampleSwatch("maroon-lehenga", "#7A1636", "wedding under 3600")}
            >
              <Camera size={13} /> Maroon Bridal Look
            </button>
            <button
              className="btn-outline"
              onClick={() => useSampleSwatch("pink-gown", "#C95A9C", "in green under 3500")}
            >
              <Camera size={13} /> Pink Gown → Green Shift
            </button>
            <button
              className="btn-outline"
              onClick={() => useSampleSwatch("navy-formal", "#1F355E", "formal minimalist")}
            >
              <Camera size={13} /> Navy Formal Look
            </button>
          </div>

          <button className="btn-primary" onClick={runSearch} disabled={loading}>
            <Sparkles size={14} />
            {loading ? "Analyzing Visual & Text Embeddings..." : "Find Visually Similar Rentals"}
          </button>
          {error && (
            <div style={{ color: "#b5243c", fontSize: 12.5, marginTop: 8 }}>{error}</div>
          )}
        </div>
      </div>

      {results && (
        <div>
          <div className="intent-bar">
            <span style={{ fontSize: 12, fontWeight: 700 }}>AMMR Subspace Weights:</span>
            <span className="intent-chip">
              Color: {Math.round(results.subspace_weights.color * 100)}%
            </span>
            <span className="intent-chip">
              Silhouette: {Math.round(results.subspace_weights.silhouette * 100)}%
            </span>
            <span className="intent-chip">
              Texture: {Math.round(results.subspace_weights.texture * 100)}%
            </span>
            {results.parsed_intent?.color && (
              <span className="intent-chip">Target Color: {results.parsed_intent.color}</span>
            )}
            {results.parsed_intent?.negated_attributes?.map((n) => (
              <span key={n} className="intent-chip neg">
                Excluded: {n}
              </span>
            ))}
          </div>

          <div className="product-grid">
            {results.items.slice(0, 6).map((item) => (
              <div key={item.product.id} className="product-card">
                <div className="product-img-wrap" style={{ height: 170 }}>
                  <img src={item.product.image_url} alt={item.product.name} />
                  <span className={`badge-avail ${item.is_available ? "ok" : "booked"}`}>
                    {Math.round(item.score * 100)}% Match
                  </span>
                </div>
                <div className="product-body">
                  <h4 className="product-name">{item.product.name}</h4>
                  <div className="product-price">
                    ₹ {item.effective_price.toLocaleString("en-IN")} <span>/ {rentalDays}d</span>
                  </div>
                  <p className="rationale-text">{item.rationale}</p>
                  <button
                    className="btn-primary"
                    onClick={() => {
                      onClose();
                      onBook(item.product);
                    }}
                  >
                    Book Now
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </ModalShell>
  );
}

export function AlternativesModal({
  targetProduct,
  maxBudget,
  size,
  rentalDays = 3,
  onClose,
  onBook,
}) {
  const [data, setData] = useState(null);
  const [budgetInput, setBudgetInput] = useState(maxBudget || "");

  const load = (b) => {
    api
      .getAlternatives(targetProduct.id, b || undefined, size, rentalDays)
      .then(setData)
      .catch(() => {});
  };

  useEffect(() => {
    load(budgetInput);
  }, [targetProduct.id]);

  return (
    <ModalShell
      title={`Smart Alternatives for ${targetProduct.name}`}
      onClose={onClose}
      maxWidth={800}
    >
      <div
        style={{
          display: "flex",
          gap: 12,
          alignItems: "center",
          justifyContent: "space-between",
          background: "#fff5f7",
          padding: 12,
          borderRadius: 12,
          marginBottom: 14,
        }}
      >
        <div style={{ fontSize: 13 }}>
          <strong>Why alternatives?</strong> {data?.reason || "Finding available similar options"}
        </div>
        <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
          <input
            type="number"
            placeholder="Max ₹ budget"
            value={budgetInput}
            onChange={(e) => setBudgetInput(e.target.value)}
            style={{
              width: 130,
              padding: "6px 10px",
              borderRadius: 8,
              border: "1px solid var(--border-light)",
            }}
          />
          <button className="btn-soft" onClick={() => load(budgetInput)}>
            Refine
          </button>
        </div>
      </div>

      {!data ? (
        <div>Loading smart alternatives...</div>
      ) : data.alternatives.length === 0 ? (
        <div style={{ color: "var(--text-muted)", fontSize: 13 }}>
          No alternatives matched that strict budget cap. Try increasing your max budget.
        </div>
      ) : (
        <div className="product-grid">
          {data.alternatives.map((alt) => (
            <div key={alt.product.id} className="product-card">
              <div className="product-img-wrap" style={{ height: 175 }}>
                <img src={alt.product.image_url} alt={alt.product.name} />
                <span className="badge-avail ok">Available</span>
              </div>
              <div className="product-body">
                <h4 className="product-name">{alt.product.name}</h4>
                <div className="product-price">
                  ₹ {alt.effective_price.toLocaleString("en-IN")}{" "}
                  {alt.savings_vs_original > 0 && (
                    <span style={{ color: "#16794b", fontWeight: 700 }}>
                      (Save ₹{Math.round(alt.savings_vs_original)})
                    </span>
                  )}
                </div>
                <p className="rationale-text">{alt.rationale}</p>
                <button
                  className="btn-primary"
                  onClick={() => {
                    onClose();
                    onBook(alt.product);
                  }}
                >
                  Book Alternative
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </ModalShell>
  );
}

export function CompleteOutfitModal({ outfit, rentalDays = 3, onClose, onBookHero, onBookBundle }) {
  if (!outfit || !outfit.hero) return null;

  return (
    <ModalShell title="Complete Outfit Recommendation" onClose={onClose} maxWidth={820}>
      <p style={{ marginTop: 0, fontSize: 13.5, color: "var(--text-muted)" }}>
        {outfit.rationale}
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "220px 1fr",
          gap: 18,
          marginBottom: 18,
        }}
      >
        <div className="product-card">
          <div className="product-img-wrap" style={{ height: 220 }}>
            <img src={outfit.hero.image_url} alt={outfit.hero.name} />
            <span className="badge-avail ok">Hero Outfit</span>
          </div>
          <div className="product-body">
            <h4 className="product-name">{outfit.hero.name}</h4>
            <div className="product-price">
              ₹ {Number(outfit.hero_price).toLocaleString("en-IN")}{" "}
              <span>/ {rentalDays}d</span>
            </div>
          </div>
        </div>

        <div style={{ display: "grid", gridTemplateColumns: "repeat(2, 1fr)", gap: 12 }}>
          {outfit.pieces.map((pc) => (
            <div
              key={pc.product.id}
              style={{
                display: "flex",
                gap: 10,
                border: "1px solid var(--border-light)",
                borderRadius: 12,
                padding: 10,
                background: "#fcf9fa",
              }}
            >
              <img
                src={pc.product.image_url}
                alt={pc.product.name}
                style={{ width: 68, height: 82, objectFit: "contain", borderRadius: 8 }}
              />
              <div style={{ flex: 1 }}>
                <div style={{ fontSize: 10.5, fontWeight: 700, color: "var(--accent-pink)" }}>
                  {pc.slot} • {Math.round(pc.compatibility_score * 100)}% Match
                </div>
                <div style={{ fontSize: 13, fontWeight: 700 }}>{pc.product.name}</div>
                <div style={{ fontSize: 12.5, fontWeight: 600, marginTop: 2 }}>
                  ₹ {pc.effective_price.toLocaleString("en-IN")}
                </div>
                <div style={{ fontSize: 11, color: "var(--text-muted)", marginTop: 2 }}>
                  {pc.rationale}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          background: "var(--bg-soft-green)",
          borderRadius: 14,
          padding: "14px 18px",
        }}
      >
        <div>
          <div style={{ fontSize: 13, color: "#155d3b", fontWeight: 600 }}>
            Complete Look Bundle (10% Off + {outfit.co2_saved_kg} kg CO₂ Saved)
          </div>
          <div style={{ fontSize: 20, fontWeight: 700, color: "var(--text-navy)" }}>
            ₹ {Number(outfit.discounted_bundle_price).toLocaleString("en-IN")}{" "}
            <span
              style={{
                fontSize: 13,
                textDecoration: "line-through",
                color: "var(--text-muted)",
                fontWeight: 500,
              }}
            >
              ₹ {Number(outfit.total_bundle_price).toLocaleString("en-IN")}
            </span>
          </div>
        </div>
        <div style={{ display: "flex", gap: 10 }}>
          <button
            className="btn-outline"
            onClick={() => {
              onClose();
              onBookHero(outfit.hero);
            }}
          >
            Book Main Outfit Only
          </button>
          <button
            className="btn-primary"
            onClick={() => {
              onClose();
              onBookBundle(outfit);
            }}
          >
            <CheckCircle2 size={14} /> Book Complete Outfit
          </button>
        </div>
      </div>
    </ModalShell>
  );
}

export function SizeChartModal({ initialMeasurements, onClose, onSaveProfile, user }) {
  const [form, setForm] = useState({
    height_cm: initialMeasurements?.height_cm || 165,
    weight_kg: initialMeasurements?.weight_kg || 58,
    bust_cm: initialMeasurements?.bust_cm || 88,
    waist_cm: initialMeasurements?.waist_cm || 72,
    hip_cm: initialMeasurements?.hip_cm || 96,
    fit_preference: initialMeasurements?.fit_preference || "regular",
  });
  const [prediction, setPrediction] = useState(null);

  useEffect(() => {
    api.recommendSize(form).then(setPrediction).catch(() => {});
  }, [form]);

  return (
    <ModalShell title="AI-Based Size Recommendation & Size Chart" onClose={onClose} maxWidth={740}>
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16, marginBottom: 16 }}>
        <div>
          <div style={{ fontWeight: 700, marginBottom: 8, fontSize: 14 }}>
            <Ruler size={14} style={{ verticalAlign: "middle", marginRight: 6 }} />
            Adjust Your Body Measurements
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            {[
              ["height_cm", "Height (cm)"],
              ["weight_kg", "Weight (kg)"],
              ["bust_cm", "Bust (cm)"],
              ["waist_cm", "Waist (cm)"],
              ["hip_cm", "Hip (cm)"],
            ].map(([key, label]) => (
              <div className="filter-field" key={key}>
                <label>{label}</label>
                <input
                  type="number"
                  value={form[key]}
                  onChange={(e) => setForm({ ...form, [key]: Number(e.target.value) })}
                />
              </div>
            ))}
            <div className="filter-field">
              <label>Fit Preference</label>
              <select
                value={form.fit_preference}
                onChange={(e) => setForm({ ...form, fit_preference: e.target.value })}
              >
                <option value="slim">Slim / Snug</option>
                <option value="regular">Regular</option>
                <option value="relaxed">Relaxed / Flowy</option>
              </select>
            </div>
          </div>
          {user && (
            <button
              className="btn-soft"
              style={{ marginTop: 12 }}
              onClick={() => onSaveProfile(form)}
            >
              Save to My Profile
            </button>
          )}
        </div>

        <div className="recommended-size-box" style={{ padding: 18 }}>
          <div style={{ fontSize: 13, fontWeight: 600 }}>AI Recommended Size</div>
          <div className="size-circle">{prediction?.recommended_size || "M"}</div>
          <div style={{ fontSize: 12.5, fontWeight: 700, color: "#16794b", marginBottom: 6 }}>
            {prediction?.confidence || 92}% Fit Confidence
          </div>
          <div style={{ fontSize: 12, color: "var(--text-muted)", marginBottom: 12 }}>
            {prediction?.rationale}
          </div>
          {prediction?.size_probabilities && (
            <div style={{ width: "100%", textAlign: "left" }}>
              {Object.entries(prediction.size_probabilities).map(([sz, pct]) => (
                <div
                  key={sz}
                  style={{
                    display: "flex",
                    alignItems: "center",
                    gap: 8,
                    fontSize: 11,
                    marginBottom: 4,
                  }}
                >
                  <span style={{ width: 26, fontWeight: 700 }}>{sz}</span>
                  <div
                    style={{
                      flex: 1,
                      height: 7,
                      background: "#dceee3",
                      borderRadius: 99,
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        width: `${Math.min(100, pct)}%`,
                        height: "100%",
                        background: sz === prediction.recommended_size ? "#198754" : "#80bfa0",
                      }}
                    />
                  </div>
                  <span style={{ width: 38, textAlign: "right" }}>{pct}%</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {prediction?.size_chart && (
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12.5 }}>
          <thead>
            <tr style={{ background: "#f7f3f5", textAlign: "left" }}>
              <th style={{ padding: 8 }}>Size</th>
              <th style={{ padding: 8 }}>Bust (cm)</th>
              <th style={{ padding: 8 }}>Waist (cm)</th>
              <th style={{ padding: 8 }}>Hip (cm)</th>
              <th style={{ padding: 8 }}>Height (cm)</th>
              <th style={{ padding: 8 }}>Weight (kg)</th>
            </tr>
          </thead>
          <tbody>
            {prediction.size_chart.map((r) => (
              <tr
                key={r.size}
                style={{
                  borderBottom: "1px solid var(--border-light)",
                  background:
                    r.size === prediction.recommended_size ? "#eef9f3" : "transparent",
                  fontWeight: r.size === prediction.recommended_size ? 700 : 400,
                }}
              >
                <td style={{ padding: 8 }}>{r.size}</td>
                <td style={{ padding: 8 }}>{r.bust}</td>
                <td style={{ padding: 8 }}>{r.waist}</td>
                <td style={{ padding: 8 }}>{r.hip}</td>
                <td style={{ padding: 8 }}>{r.height}</td>
                <td style={{ padding: 8 }}>{r.weight}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </ModalShell>
  );
}

export function ProductDetailModal({ productId, user, onClose, onBook, onOpenOutfit }) {
  const [detail, setDetail] = useState(null);
  const [rating, setRating] = useState(5);
  const [fitFeedback, setFitFeedback] = useState("perfect");
  const [comment, setComment] = useState("");

  const load = () => {
    api.getProductDetail(productId).then(setDetail).catch(() => {});
  };

  useEffect(() => {
    load();
  }, [productId]);

  const handleReview = async (e) => {
    e.preventDefault();
    if (!comment.trim()) return;
    await api.submitReview({ product_id: productId, rating, fit_feedback: fitFeedback, comment });
    setComment("");
    load();
  };

  if (!detail) return <ModalShell title="Loading..." onClose={onClose}>Loading details...</ModalShell>;
  const p = detail.product;

  return (
    <ModalShell title={p.name} onClose={onClose} maxWidth={780}>
      <div style={{ display: "grid", gridTemplateColumns: "240px 1fr", gap: 20 }}>
        <img
          src={p.image_url}
          alt={p.name}
          style={{
            width: "100%",
            height: 300,
            objectFit: "contain",
            background: "#f9f5f3",
            borderRadius: 14,
            border: "1px solid var(--border-light)",
          }}
        />
        <div>
          <div style={{ fontSize: 12.5, color: "var(--accent-pink)", fontWeight: 700 }}>
            {p.brand} • {p.category} • {p.occasion}
          </div>
          <h2 style={{ margin: "4px 0 8px", fontSize: 22 }}>{p.name}</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 10 }}>
            <Star size={15} fill="#F4B400" color="#F4B400" />
            <strong>{p.rating}</strong>
            <span style={{ color: "var(--text-muted)", fontSize: 13 }}>
              ({p.review_count} reviews)
            </span>
            <span style={{ color: "#16794b", fontSize: 12.5, fontWeight: 600 }}>
              • Saves {p.sustainability_co2_saved_kg} kg CO₂
            </span>
          </div>
          <p style={{ fontSize: 13.5, color: "#4d4b63", lineHeight: 1.55 }}>{p.description}</p>
          <div style={{ fontSize: 13, marginBottom: 12 }}>
            <strong>Fabric:</strong> {p.fabric} &nbsp;|&nbsp; <strong>Style:</strong> {p.style} &nbsp;|&nbsp;{" "}
            <strong>Color:</strong> {p.color}
          </div>
          <div style={{ fontSize: 20, fontWeight: 700, marginBottom: 12 }}>
            ₹ {p.rental_price_3d.toLocaleString("en-IN")}{" "}
            <span style={{ fontSize: 13, fontWeight: 500, color: "var(--text-muted)" }}>
              / 3 days (Retail: ₹{p.retail_price.toLocaleString("en-IN")})
            </span>
          </div>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 14 }}>
            {Object.entries(detail.remaining_stock || {}).map(([sz, cnt]) => (
              <span key={sz} className="mini-pill">
                Size {sz}: {cnt > 0 ? `${cnt} left` : "Booked"}
              </span>
            ))}
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            <button
              className="btn-primary"
              onClick={() => {
                onClose();
                onBook(p);
              }}
            >
              Book Rental
            </button>
            {!p.is_accessory && (
              <button
                className="btn-outline"
                onClick={() => {
                  onClose();
                  onOpenOutfit(p.id);
                }}
              >
                View Complete Outfit
              </button>
            )}
          </div>
        </div>
      </div>

      <hr style={{ margin: "18px 0", border: "none", borderTop: "1px solid var(--border-light)" }} />
      <h4 style={{ margin: "0 0 10px" }}>Renter Reviews & Fit Feedback</h4>
      {detail.reviews.length === 0 ? (
        <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
          No customer reviews yet. Rent and share fit feedback!
        </div>
      ) : (
        <div style={{ display: "flex", flexDirection: "column", gap: 8, marginBottom: 14 }}>
          {detail.reviews.map((r) => (
            <div
              key={r.id}
              style={{
                background: "#faf7f8",
                padding: 10,
                borderRadius: 10,
                fontSize: 12.5,
              }}
            >
              <strong>{r.user_name}</strong> • {r.rating}★ • Fit:{" "}
              <span style={{ textTransform: "capitalize", fontWeight: 600 }}>{r.fit_feedback}</span>
              <div style={{ color: "#4b4a5e", marginTop: 3 }}>{r.comment}</div>
            </div>
          ))}
        </div>
      )}

      {user && (
        <form onSubmit={handleReview} style={{ display: "flex", gap: 8, marginTop: 10 }}>
          <select value={rating} onChange={(e) => setRating(Number(e.target.value))}>
            <option value={5}>5 ★</option>
            <option value={4}>4 ★</option>
            <option value={3}>3 ★</option>
          </select>
          <select value={fitFeedback} onChange={(e) => setFitFeedback(e.target.value)}>
            <option value="perfect">Fit: True to Size</option>
            <option value="tight">Fit: Runs Tight</option>
            <option value="loose">Fit: Runs Loose</option>
          </select>
          <input
            type="text"
            placeholder="Share your rental & fit experience..."
            value={comment}
            onChange={(e) => setComment(e.target.value)}
            style={{
              flex: 1,
              padding: "7px 10px",
              borderRadius: 8,
              border: "1px solid var(--border-light)",
            }}
          />
          <button className="btn-soft" type="submit">
            Post Review
          </button>
        </form>
      )}
    </ModalShell>
  );
}

export function AuthModal({ onClose, onSuccess }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("sarah@stylerent.com");
  const [password, setPassword] = useState("sarah123");
  const [error, setError] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setError("");
    try {
      const res =
        mode === "login"
          ? await api.login(email, password)
          : await api.register({ name, email, password });
      onSuccess(res);
    } catch (err) {
      setError(err.message);
    }
  };

  const quickLogin = async (em, pw) => {
    setError("");
    try {
      const res = await api.login(em, pw);
      onSuccess(res);
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <ModalShell
      title={mode === "login" ? "Sign In to StyleRent" : "Create StyleRent Account"}
      onClose={onClose}
      maxWidth={440}
    >
      <div style={{ display: "flex", gap: 8, marginBottom: 14 }}>
        <button
          className="btn-soft"
          style={{ flex: 1, justifyContent: "center" }}
          onClick={() => quickLogin("sarah@stylerent.com", "sarah123")}
        >
          Demo: Sarah (Customer)
        </button>
        <button
          className="btn-outline"
          style={{ flex: 1, justifyContent: "center" }}
          onClick={() => quickLogin("admin@stylerent.com", "admin123")}
        >
          Demo: Admin
        </button>
      </div>

      <form onSubmit={submit} style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        {mode === "register" && (
          <div className="filter-field">
            <label>Full Name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
        )}
        <div className="filter-field">
          <label>Email</label>
          <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </div>
        <div className="filter-field">
          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>
        {error && <div style={{ color: "#b5243c", fontSize: 12.5 }}>{error}</div>}
        <button className="btn-primary" type="submit" style={{ marginTop: 6 }}>
          {mode === "login" ? "Sign In" : "Create Account"}
        </button>
      </form>

      <div style={{ marginTop: 14, textAlign: "center", fontSize: 12.5 }}>
        {mode === "login" ? (
          <span>
            New to StyleRent?{" "}
            <button
              style={{ border: "none", background: "none", color: "var(--accent-pink)", cursor: "pointer", fontWeight: 600 }}
              onClick={() => setMode("register")}
            >
              Register here
            </button>
          </span>
        ) : (
          <span>
            Already registered?{" "}
            <button
              style={{ border: "none", background: "none", color: "var(--accent-pink)", cursor: "pointer", fontWeight: 600 }}
              onClick={() => setMode("login")}
            >
              Sign In
            </button>
          </span>
        )}
      </div>
    </ModalShell>
  );
}
