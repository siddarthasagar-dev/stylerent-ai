import React, { useEffect, useState } from "react";
import { BarChart3, Leaf, Package, PlusCircle, ShoppingBag } from "lucide-react";
import { api } from "../api";

export default function AdminView({ onProductCreated, onNotify }) {
  const [report, setReport] = useState(null);
  const [form, setForm] = useState({
    name: "",
    category: "Dresses",
    sub_category: "gown",
    occasion: "Party",
    style: "Royal",
    color: "Green",
    color_hex: "#1B5E4A",
    brand: "StyleRent Atelier",
    fabric: "Silk Organza",
    rental_price_3d: 3100,
    retail_price: 32000,
    description: "",
  });

  const load = () => {
    api.getAdminReports().then(setReport).catch((e) => onNotify(e.message, true));
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e) => {
    e.preventDefault();
    try {
      await api.createProduct({
        ...form,
        rental_price_3d: Number(form.rental_price_3d),
        retail_price: Number(form.retail_price),
        attributes: { pattern: "embroidered", fit: "regular" },
      });
      onNotify("New fashion product added & studio image generated!");
      setForm({ ...form, name: "", description: "" });
      load();
      onProductCreated();
    } catch (err) {
      onNotify(err.message, true);
    }
  };

  if (!report) return <div className="section-card">Loading Admin Reports...</div>;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(190px, 1fr))",
          gap: 14,
        }}
      >
        <div className="section-card">
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Total Rental Revenue</div>
          <div style={{ fontSize: 24, fontWeight: 700, marginTop: 6 }}>
            ₹ {Number(report.total_revenue).toLocaleString("en-IN")}
          </div>
        </div>
        <div className="section-card">
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Active / Total Bookings</div>
          <div style={{ fontSize: 24, fontWeight: 700, marginTop: 6 }}>
            {report.active_bookings} / {report.total_bookings}
          </div>
        </div>
        <div className="section-card">
          <div style={{ fontSize: 12, color: "var(--text-muted)" }}>Inventory Catalog</div>
          <div style={{ fontSize: 24, fontWeight: 700, marginTop: 6 }}>
            <Package size={18} style={{ verticalAlign: "middle", marginRight: 6 }} />
            {report.total_products} Items
          </div>
        </div>
        <div className="section-card" style={{ background: "var(--bg-soft-green)" }}>
          <div style={{ fontSize: 12, color: "#155d3b" }}>Sustainability CO₂ Saved</div>
          <div style={{ fontSize: 24, fontWeight: 700, marginTop: 6, color: "#155d3b" }}>
            <Leaf size={18} style={{ verticalAlign: "middle", marginRight: 6 }} />
            {report.total_co2_saved_kg} kg
          </div>
        </div>
      </div>

      <div className="admin-split-grid">
        <div className="section-card">
          <h3 className="section-title" style={{ marginBottom: 12 }}>
            <ShoppingBag size={17} color="var(--accent-pink)" /> Recent Rental Bookings
          </h3>
          <div className="table-scroll">
          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12.5 }}>
            <thead>
              <tr style={{ background: "#f7f3f5", textAlign: "left" }}>
                <th style={{ padding: 8 }}>Customer</th>
                <th style={{ padding: 8 }}>Product</th>
                <th style={{ padding: 8 }}>Size</th>
                <th style={{ padding: 8 }}>Dates</th>
                <th style={{ padding: 8 }}>Total</th>
                <th style={{ padding: 8 }}>Status</th>
              </tr>
            </thead>
            <tbody>
              {report.recent_bookings.map((b) => (
                <tr key={b.id} style={{ borderBottom: "1px solid var(--border-light)" }}>
                  <td style={{ padding: 8 }}>{b.user_name}</td>
                  <td style={{ padding: 8, fontWeight: 600 }}>{b.product_name}</td>
                  <td style={{ padding: 8 }}>{b.size}</td>
                  <td style={{ padding: 8 }}>
                    {b.start_date} → {b.end_date}
                  </td>
                  <td style={{ padding: 8 }}>₹{b.total_price}</td>
                  <td style={{ padding: 8 }}>
                    <span className="mini-pill size-ai">{b.status}</span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          </div>

          <h4 style={{ marginTop: 18, marginBottom: 8 }}>
            <BarChart3 size={15} style={{ verticalAlign: "middle", marginRight: 6 }} />
            Bookings by Occasion
          </h4>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
            {Object.entries(report.bookings_by_occasion || {}).map(([occ, cnt]) => (
              <span key={occ} className="intent-chip">
                {occ}: {cnt}
              </span>
            ))}
          </div>
        </div>

        <div className="section-card">
          <h3 className="section-title" style={{ marginBottom: 12 }}>
            <PlusCircle size={17} color="var(--accent-pink)" /> Add New Inventory Item
          </h3>
          <form onSubmit={handleCreate} style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 10 }}>
            <div className="filter-field" style={{ gridColumn: "1 / -1" }}>
              <label>Product Name</label>
              <input
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g. Emerald Organza Cape Gown"
              />
            </div>
            <div className="filter-field">
              <label>Category</label>
              <select value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })}>
                <option>Dresses</option>
                <option>Ethnic</option>
                <option>Menswear</option>
                <option>Outerwear</option>
                <option>Footwear</option>
                <option>Accessories</option>
              </select>
            </div>
            <div className="filter-field">
              <label>Silhouette</label>
              <select value={form.sub_category} onChange={(e) => setForm({ ...form, sub_category: e.target.value })}>
                <option value="gown">Gown</option>
                <option value="lehenga">Lehenga</option>
                <option value="saree">Saree</option>
                <option value="anarkali">Anarkali</option>
                <option value="dress">Dress</option>
                <option value="blazer">Blazer</option>
              </select>
            </div>
            <div className="filter-field">
              <label>Occasion</label>
              <select value={form.occasion} onChange={(e) => setForm({ ...form, occasion: e.target.value })}>
                <option>Wedding</option>
                <option>Party</option>
                <option>Festive</option>
                <option>Formal</option>
                <option>Casual</option>
              </select>
            </div>
            <div className="filter-field">
              <label>Style</label>
              <select value={form.style} onChange={(e) => setForm({ ...form, style: e.target.value })}>
                <option>Traditional</option>
                <option>Royal</option>
                <option>Contemporary</option>
                <option>Minimalist</option>
                <option>Bohemian</option>
              </select>
            </div>
            <div className="filter-field">
              <label>Color</label>
              <input value={form.color} onChange={(e) => setForm({ ...form, color: e.target.value })} />
            </div>
            <div className="filter-field">
              <label>Color Hex</label>
              <input type="color" value={form.color_hex} onChange={(e) => setForm({ ...form, color_hex: e.target.value })} style={{ height: 36, padding: 2 }} />
            </div>
            <div className="filter-field">
              <label>3-Day Rental (₹)</label>
              <input type="number" value={form.rental_price_3d} onChange={(e) => setForm({ ...form, rental_price_3d: e.target.value })} />
            </div>
            <div className="filter-field">
              <label>Retail Price (₹)</label>
              <input type="number" value={form.retail_price} onChange={(e) => setForm({ ...form, retail_price: e.target.value })} />
            </div>
            <div className="filter-field" style={{ gridColumn: "1 / -1" }}>
              <label>Description</label>
              <input
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Fabric & styling notes..."
              />
            </div>
            <button className="btn-primary" type="submit" style={{ gridColumn: "1 / -1" }}>
              Add Product to Inventory
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
