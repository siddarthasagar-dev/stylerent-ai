import React, { useEffect, useState } from "react";
import {
  ArrowRight,
  Calendar,
  Camera,
  ChevronRight,
  Heart,
  History,
  Home,
  Layers,
  LogOut,
  RefreshCw,
  Ruler,
  Search,
  Settings,
  ShieldCheck,
  Shirt,
  ShoppingBag,
  SlidersHorizontal,
  Sparkles,
  User as UserIcon,
} from "lucide-react";
import { api, getStoredToken, setStoredToken } from "./api";
import AdminView from "./components/AdminView";
import {
  AlternativesModal,
  AuthModal,
  BookingModal,
  CompleteOutfitModal,
  ImageSearchModal,
  ProductDetailModal,
  SizeChartModal,
} from "./components/Modals";
import ProductCard from "./components/ProductCard";
import StylistChatView from "./components/StylistChatView";

const COLOR_SWATCHES = [
  { name: "All", hex: "linear-gradient(135deg,#e94,#49e,#4b7)" },
  { name: "Maroon", hex: "#7A1636" },
  { name: "Pink", hex: "#D87A9E" },
  { name: "Purple", hex: "#7B52AB" },
  { name: "Blue", hex: "#4D79B3" },
  { name: "Green", hex: "#286B4E" },
  { name: "Gold", hex: "#D99B26" },
  { name: "Black", hex: "#20242E" },
  { name: "Ivory", hex: "#EFECE6" },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("home");
  const [user, setUser] = useState(null);
  const [toast, setToast] = useState(null);
  const [mobileFiltersOpen, setMobileFiltersOpen] = useState(false);

  // Filters matching Slide 9
  const [searchText, setSearchText] = useState("");
  const [occasion, setOccasion] = useState("All");
  const [category, setCategory] = useState("All");
  const [sizeFilter, setSizeFilter] = useState("All");
  const [colorFilter, setColorFilter] = useState("All");
  const [styleFilter, setStyleFilter] = useState("All");
  const [budgetPreset, setBudgetPreset] = useState("all");
  const [rentalDays, setRentalDays] = useState(3);

  // Data state
  const [recData, setRecData] = useState({ items: [], parsed_intent: {} });
  const [allCatalog, setAllCatalog] = useState([]);
  const [catalogTotal, setCatalogTotal] = useState(0);
  const [catalogPage, setCatalogPage] = useState(1);
  const [catalogTotalPages, setCatalogTotalPages] = useState(1);
  const [categoryCounts, setCategoryCounts] = useState({});
  const [browseCategory, setBrowseCategory] = useState("All");
  const [outfitData, setOutfitData] = useState(null);
  const [sizePred, setSizePred] = useState(null);
  const [wishlistIds, setWishlistIds] = useState(new Set());
  const [wishlistProducts, setWishlistProducts] = useState([]);
  const [bookings, setBookings] = useState([]);
  const [loadingRecs, setLoadingRecs] = useState(false);

  // Modals
  const [bookingModal, setBookingModal] = useState(null);
  const [imageModalOpen, setImageModalOpen] = useState(false);
  const [altModalProduct, setAltModalProduct] = useState(null);
  const [outfitModalOpen, setOutfitModalOpen] = useState(false);
  const [sizeModalOpen, setSizeModalOpen] = useState(false);
  const [detailProductId, setDetailProductId] = useState(null);
  const [authModalOpen, setAuthModalOpen] = useState(false);

  // Profile measurements draft
  const [profileDraft, setProfileDraft] = useState({
    height_cm: 165,
    weight_kg: 58,
    bust_cm: 88,
    waist_cm: 72,
    hip_cm: 96,
    fit_preference: "regular",
    preferred_style: "Traditional",
  });

  const notify = (msg, isError = false) => {
    setToast({ msg, isError });
    setTimeout(() => setToast(null), 3500);
  };

  const budgetBounds = (preset) => {
    if (preset === "under2000") return { min_budget: null, max_budget: 2000 };
    if (preset === "2000-3500") return { min_budget: 2000, max_budget: 3500 };
    if (preset === "2000-5000") return { min_budget: 2000, max_budget: 5000 };
    return { min_budget: null, max_budget: null };
  };

  const runSearch = async (override = {}) => {
    setLoadingRecs(true);
    try {
      const b = budgetBounds(override.budgetPreset ?? budgetPreset);
      const res = await api.searchRecommendations({
        query: override.query ?? searchText,
        occasion: (override.occasion ?? occasion) === "All" ? null : override.occasion ?? occasion,
        category: (override.category ?? category) === "All" ? null : override.category ?? category,
        size: (override.size ?? sizeFilter) === "All" ? null : override.size ?? sizeFilter,
        color: (override.color ?? colorFilter) === "All" ? null : override.color ?? colorFilter,
        style: (override.style ?? styleFilter) === "All" ? null : override.style ?? styleFilter,
        min_budget: b.min_budget,
        max_budget: b.max_budget,
        rental_days: override.rentalDays ?? rentalDays,
        session_id: "web-session",
      });
      setRecData(res);
      if (res.items?.length > 0) {
        loadOutfit(res.items[0].product.id, override.rentalDays ?? rentalDays);
      }
    } catch (err) {
      notify(err.message, true);
    } finally {
      setLoadingRecs(false);
    }
  };

  const loadOutfit = async (productId = null, days = rentalDays) => {
    try {
      const res = await api.getCompleteOutfit(productId, occasion === "All" ? null : occasion, days);
      setOutfitData(res);
    } catch {
      // ignore
    }
  };

  const loadUserExtras = async () => {
    try {
      const [wl, bks] = await Promise.all([api.getWishlist(), api.getBookings()]);
      const safeWl = Array.isArray(wl) ? wl : [];
      const safeBks = Array.isArray(bks) ? bks : [];
      setWishlistProducts(safeWl);
      setWishlistIds(new Set(safeWl.map((p) => p.id)));
      setBookings(safeBks);
    } catch {
      // ignore
    }
  };

  const loadSizeAI = async (meas) => {
    try {
      const res = await api.recommendSize(meas);
      setSizePred(res);
    } catch {
      // ignore
    }
  };

  const initSession = async () => {
    const authPromise = (async () => {
      const existing = getStoredToken();
      if (existing) {
        const me = await api.getMe();
        return me;
      }
      if (!localStorage.getItem("stylerent_signed_out")) {
        const loginRes = await api.login("sarah@stylerent.com", "sarah123");
        setStoredToken(loginRes.access_token);
        return loginRes.user;
      }
      return null;
    })().catch(() => null);

    // Fire catalog, initial recommendations, and auth concurrently for fast initial load
    const [catRes, _, me] = await Promise.all([
      api.getProducts({ page: 1, limit: 36 }).catch(() => ({ items: [], total: 0 })),
      runSearch(),
      authPromise,
    ]);

    setAllCatalog(catRes.items || []);
    setCatalogTotal(catRes.total || 0);
    setCatalogPage(catRes.page || 1);
    setCatalogTotalPages(catRes.total_pages || 1);
    setCategoryCounts(catRes.category_counts || {});

    if (me && me.id) {
      setUser(me);
      setProfileDraft({
        height_cm: me.height_cm,
        weight_kg: me.weight_kg,
        bust_cm: me.bust_cm,
        waist_cm: me.waist_cm,
        hip_cm: me.hip_cm,
        fit_preference: me.fit_preference,
        preferred_style: me.preferred_style,
      });
      await Promise.all([loadSizeAI(me), loadUserExtras()]);
    } else {
      await loadSizeAI(profileDraft);
    }
  };

  useEffect(() => {
    initSession();
  }, []);

  const loadCatalogPage = async (nextPage = 1, nextCategory = browseCategory, q = searchText) => {
    try {
      const params = { page: nextPage, limit: 36 };
      if (nextCategory && nextCategory !== "All") params.category = nextCategory;
      if (q && q.trim()) params.search = q.trim();
      const res = await api.getProducts(params);
      setAllCatalog(res.items || []);
      setCatalogTotal(res.total || 0);
      setCatalogPage(res.page || 1);
      setCatalogTotalPages(res.total_pages || 1);
      if (res.category_counts) setCategoryCounts(res.category_counts);
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      notify(err.message, true);
    }
  };

  const handleToggleWishlist = async (productId) => {
    if (!user) {
      setAuthModalOpen(true);
      return;
    }
    try {
      const res = await api.toggleWishlist(productId);
      const next = new Set(wishlistIds);
      if (res.wishlisted) {
        next.add(productId);
        notify("Added to Wishlist");
      } else {
        next.delete(productId);
        notify("Removed from Wishlist");
      }
      setWishlistIds(next);
      loadUserExtras();
    } catch (err) {
      notify(err.message, true);
    }
  };

  const handleDislike = async (productId) => {
    try {
      await api.recordFeedback(productId, "reject", "web-session");
      notify("AMMR Session Memory updated — down-ranking similar styles.");
      runSearch();
    } catch (err) {
      notify(err.message, true);
    }
  };

  const handleBooked = async (res) => {
    setBookingModal(null);
    notify(`Booking confirmed for ${res.product.name}! Saved ~${res.co2_saved_kg} kg CO₂.`);
    await loadUserExtras();
    await runSearch();
  };

  const handleBookBundle = async (outfit) => {
    if (!user) {
      setAuthModalOpen(true);
      return;
    }
    const tomorrow = new Date(Date.now() + 86400000).toISOString().slice(0, 10);
    try {
      const heroSize = sizePred?.recommended_size || "M";
      await api.createBooking({
        product_id: outfit.hero.id,
        size: outfit.hero.available_sizes?.includes(heroSize)
          ? heroSize
          : outfit.hero.available_sizes?.[0] || "M",
        start_date: tomorrow,
        duration_days: rentalDays,
        occasion_note: `Complete Outfit Bundle (${outfit.hero.occasion})`,
      });
      for (const pc of outfit.pieces || []) {
        const p = pc.product;
        const sz = p.available_sizes?.includes(heroSize)
          ? heroSize
          : p.available_sizes?.[0] || "Free";
        await api.createBooking({
          product_id: p.id,
          size: sz,
          start_date: tomorrow,
          duration_days: rentalDays,
          occasion_note: `Bundle piece for ${outfit.hero.name}`,
        });
      }
      notify(`Complete Outfit booked! You saved ${outfit.co2_saved_kg} kg CO₂.`);
      loadUserExtras();
      runSearch();
    } catch (err) {
      notify(err.message, true);
    }
  };

  const handleSaveMeasurements = async (meas) => {
    try {
      const updated = await api.updateMeasurements(meas);
      setUser(updated);
      setProfileDraft({ ...profileDraft, ...meas });
      await loadSizeAI(updated);
      notify("Body measurements saved & AI Size updated!");
      runSearch();
    } catch (err) {
      notify(err.message, true);
    }
  };

  const handleAuthSuccess = async (res) => {
    localStorage.removeItem("stylerent_signed_out");
    setStoredToken(res.access_token);
    setUser(res.user);
    setAuthModalOpen(false);
    setProfileDraft({
      height_cm: res.user.height_cm,
      weight_kg: res.user.weight_kg,
      bust_cm: res.user.bust_cm,
      waist_cm: res.user.waist_cm,
      hip_cm: res.user.hip_cm,
      fit_preference: res.user.fit_preference,
      preferred_style: res.user.preferred_style,
    });
    await loadSizeAI(res.user);
    await loadUserExtras();
    await runSearch();
    notify(`Welcome back, ${res.user.name}!`);
  };

  const handleSignOut = () => {
    localStorage.setItem("stylerent_signed_out", "1");
    setStoredToken("");
    setUser(null);
    setBookings([]);
    setWishlistIds(new Set());
    setWishlistProducts([]);
    setActiveTab("home");
    notify("Signed out");
  };

  const activeBookings = bookings.filter((b) => b.status === "confirmed");
  const pastBookings = bookings.filter((b) => b.status !== "confirmed");
  const totalCo2 = bookings
    .filter((b) => b.status !== "cancelled")
    .reduce((acc, b) => acc + (b.product?.sustainability_co2_saved_kg || 14), 0);

  return (
    <div className="app-shell">
      {/* Sidebar */}
      <aside className="sidebar">
        <div>
          <div className="brand-box">
            <div className="brand-logo">
              <Shirt size={20} />
            </div>
            <div>
              <div className="brand-name">StyleRent</div>
              <div className="brand-tag">Wear More. Own Less.</div>
            </div>
          </div>

          <nav className="nav-list">
            {[
              ["home", "Home", Home],
              ["browse", "Browse Products", ShoppingBag],
              ["bookings", `My Bookings (${activeBookings.length})`, Calendar],
              ["profile", "My Profile", UserIcon],
              ["wishlist", `Wishlist (${wishlistProducts.length})`, Heart],
              ["history", "Rental History", History],
              ["stylist", "AI Stylist Chat", Sparkles],
            ].map(([id, label, Icon]) => (
              <button
                key={id}
                className={`nav-item ${activeTab === id ? "active" : ""}`}
                onClick={() => setActiveTab(id)}
              >
                <Icon size={17} />
                <span>{label}</span>
              </button>
            ))}

            {user?.role === "admin" && (
              <button
                className={`nav-item ${activeTab === "admin" ? "active" : ""}`}
                onClick={() => setActiveTab("admin")}
              >
                <ShieldCheck size={17} />
                <span>Admin Dashboard</span>
              </button>
            )}
          </nav>
        </div>

        <div className="eco-card">
          <div className="eco-title">Sustainable Fashion for a Better Tomorrow</div>
          <div className="eco-sub">
            {totalCo2 > 0
              ? `Your rentals saved ${totalCo2.toFixed(1)} kg CO₂!`
              : "Renting cuts garment waste & water usage by 60%."}
          </div>
          <span className="eco-pill">Rent • Reuse • Repeat</span>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="main-area">
        <header className="topbar">
          <div className="mobile-top-row">
            <div className="mobile-brand-inline" onClick={() => setActiveTab("home")}>
              <div className="brand-logo" style={{ width: 32, height: 32, borderRadius: 9 }}>
                <Shirt size={17} />
              </div>
              <div>
                <div style={{ fontSize: 16, fontWeight: 700, lineHeight: 1.1 }}>StyleRent</div>
                <div style={{ fontSize: 10, color: "var(--text-muted)" }}>Wear More. Own Less.</div>
              </div>
            </div>

            <div className="topbar-actions">
              <button
                className="btn-soft"
                onClick={() => setImageModalOpen(true)}
                title="Image-Based & Mixed-Modality Search"
              >
                <Camera size={14} /> <span className="desktop-hide-label">Visual Search</span>
              </button>
              <button
                className="btn-soft"
                onClick={() => setActiveTab("stylist")}
                title="AI Stylist"
              >
                <Sparkles size={14} /> <span className="desktop-hide-label">AI Stylist</span>
              </button>

              {user ? (
                <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <button
                    className="btn-outline"
                    style={{ padding: "7px 10px" }}
                    onClick={() => setAuthModalOpen(true)}
                    title="Switch Account"
                  >
                    <UserIcon size={14} />{" "}
                    <span className="desktop-hide-label">Hi, </span>
                    {(user?.name || "Guest").split(" ")[0]}
                  </button>
                  <button
                    className="btn-outline"
                    onClick={handleSignOut}
                    title="Sign Out"
                    style={{ padding: 8 }}
                  >
                    <LogOut size={14} />
                  </button>
                </div>
              ) : (
                <button className="btn-primary" style={{ padding: "7px 12px" }} onClick={() => setAuthModalOpen(true)}>
                  Sign In
                </button>
              )}
            </div>
          </div>

          <form
            className="search-box"
            onSubmit={(e) => {
              e.preventDefault();
              setActiveTab("home");
              runSearch({ query: searchText });
            }}
          >
            <Search size={16} color="var(--text-muted)" />
            <input
              type="text"
              value={searchText}
              onChange={(e) => setSearchText(e.target.value)}
              placeholder='Search outfits, "Bridgerton vibes", "under 3500"...'
            />
            {searchText && (
              <button
                type="button"
                className="btn-outline"
                style={{ padding: "3px 8px", fontSize: 11 }}
                onClick={() => {
                  setSearchText("");
                  runSearch({ query: "" });
                }}
              >
                Clear
              </button>
            )}
          </form>
        </header>

        <main className="page-content">
          {activeTab === "home" && (
            <>
              {/* Hero Banner (Slide 9) */}
              <section className="hero-banner">
                <div>
                  <h1 className="hero-title">
                    AI-Based Fashion Rental and Personalized Outfit Recommendation System
                  </h1>
                  <p className="hero-sub">
                    Find the perfect outfit for your occasion with constraint-aware AI recommendations,
                    mixed-modality visual search, size prediction, and smart alternatives.
                  </p>
                  <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
                    <button
                      className="btn-primary"
                      onClick={() => setActiveTab("browse")}
                    >
                      Explore Now <ArrowRight size={15} />
                    </button>
                    <button
                      className="btn-outline"
                      onClick={() => setActiveTab("stylist")}
                    >
                      <Sparkles size={14} /> Ask Agentic Stylist
                    </button>
                  </div>
                </div>

                <div>
                  <div className="hero-script">Your Style, Our AI ♡</div>
                  <div className="hero-features">
                    <div className="hero-feat-pill">
                      <Sparkles size={15} color="var(--accent-pink)" /> Personalized Recommendations
                    </div>
                    <div className="hero-feat-pill">
                      <Layers size={15} color="var(--accent-pink)" /> Complete Outfit Suggestions
                    </div>
                    <div className="hero-feat-pill">
                      <Ruler size={15} color="var(--accent-pink)" /> AI Size Recommendation
                    </div>
                    <div className="hero-feat-pill">
                      <Camera size={15} color="var(--accent-pink)" /> Image-Based Fashion Search
                    </div>
                  </div>
                </div>
              </section>

              {/* Amazon / Flipkart Mobile Quick Category & Filter Strip */}
              <div className="mobile-strip">
                <button
                  className={`mobile-chip ${mobileFiltersOpen ? "active" : ""}`}
                  onClick={() => setMobileFiltersOpen((v) => !v)}
                >
                  <SlidersHorizontal size={13} /> Filters
                </button>
                {["All", "Wedding", "Party", "Festive", "Formal", "Casual"].map((occ) => (
                  <button
                    key={occ}
                    className={`mobile-chip ${occasion === occ ? "active" : ""}`}
                    onClick={() => {
                      setOccasion(occ);
                      runSearch({ occasion: occ });
                    }}
                  >
                    {occ === "All" ? "All Occasions" : occ}
                  </button>
                ))}
              </div>

              {/* Constraint-Aware Filter Bar (Slide 9) */}
              <section className={`filter-bar ${mobileFiltersOpen ? "" : "mobile-collapsed"}`}>
                <div className="filter-field">
                  <label>Occasion</label>
                  <select value={occasion} onChange={(e) => setOccasion(e.target.value)}>
                    <option value="All">All Occasions</option>
                    <option value="Wedding">Wedding</option>
                    <option value="Party">Party</option>
                    <option value="Festive">Festive</option>
                    <option value="Formal">Formal</option>
                    <option value="Casual">Casual</option>
                  </select>
                </div>

                <div className="filter-field">
                  <label>Category</label>
                  <select value={category} onChange={(e) => setCategory(e.target.value)}>
                    <option value="All">All Categories</option>
                    <option value="Dresses">Dresses</option>
                    <option value="Ethnic">Ethnic</option>
                    <option value="Menswear">Menswear</option>
                    <option value="Outerwear">Outerwear</option>
                    <option value="Footwear">Footwear</option>
                    <option value="Accessories">Accessories</option>
                  </select>
                </div>

                <div className="filter-field" style={{ maxWidth: 95 }}>
                  <label>Size</label>
                  <select value={sizeFilter} onChange={(e) => setSizeFilter(e.target.value)}>
                    <option value="All">Any</option>
                    <option value="XS">XS</option>
                    <option value="S">S</option>
                    <option value="M">M</option>
                    <option value="L">L</option>
                    <option value="XL">XL</option>
                  </select>
                </div>

                <div className="filter-field filter-color-full" style={{ minWidth: 215 }}>
                  <label>Color ({colorFilter})</label>
                  <div className="color-swatches">
                    {COLOR_SWATCHES.map((sw) => (
                      <button
                        key={sw.name}
                        type="button"
                        title={sw.name}
                        className={`swatch-dot ${colorFilter === sw.name ? "selected" : ""}`}
                        style={{ background: sw.hex }}
                        onClick={() => setColorFilter(sw.name)}
                      />
                    ))}
                  </div>
                </div>

                <div className="filter-field">
                  <label>Style</label>
                  <select value={styleFilter} onChange={(e) => setStyleFilter(e.target.value)}>
                    <option value="All">All Styles</option>
                    <option value="Traditional">Traditional</option>
                    <option value="Royal">Royal</option>
                    <option value="Contemporary">Contemporary</option>
                    <option value="Minimalist">Minimalist</option>
                    <option value="Bohemian">Bohemian</option>
                  </select>
                </div>

                <div className="filter-field">
                  <label>Budget (₹)</label>
                  <select value={budgetPreset} onChange={(e) => setBudgetPreset(e.target.value)}>
                    <option value="all">All Budgets</option>
                    <option value="under2000">Under ₹2,000</option>
                    <option value="2000-3500">₹2,000 - ₹3,500</option>
                    <option value="2000-5000">₹2,000 - ₹5,000</option>
                  </select>
                </div>

                <div className="filter-field" style={{ maxWidth: 115 }}>
                  <label>Duration</label>
                  <select
                    value={rentalDays}
                    onChange={(e) => setRentalDays(Number(e.target.value))}
                  >
                    <option value={1}>1 day</option>
                    <option value={2}>2 days</option>
                    <option value={3}>3 days</option>
                    <option value={5}>5 days</option>
                    <option value={7}>7 days</option>
                  </select>
                </div>

                <button
                  className="btn-primary filter-search-btn"
                  style={{ height: 37, padding: "0 18px" }}
                  onClick={() => {
                    setMobileFiltersOpen(false);
                    runSearch();
                  }}
                >
                  <Search size={14} /> Search
                </button>
              </section>

              {/* AMMR Parsed Intent Indicators */}
              {searchText.trim() && recData.parsed_intent && (
                <div className="intent-bar">
                  <span style={{ fontSize: 12, fontWeight: 700, color: "var(--text-navy)" }}>
                    AMMR Query Analysis:
                  </span>
                  {Object.entries(recData.parsed_intent.mapped_colloquialisms || {}).map(
                    ([k, v]) => (
                      <span key={k} className="intent-chip">
                        "{k}" → {v}
                      </span>
                    )
                  )}
                  {recData.parsed_intent.occasion && (
                    <span className="intent-chip">Occasion: {recData.parsed_intent.occasion}</span>
                  )}
                  {recData.parsed_intent.style && (
                    <span className="intent-chip">Style: {recData.parsed_intent.style}</span>
                  )}
                  {recData.parsed_intent.color && (
                    <span className="intent-chip">Color: {recData.parsed_intent.color}</span>
                  )}
                  {recData.parsed_intent.max_budget && (
                    <span className="intent-chip">
                      Max ₹{recData.parsed_intent.max_budget}
                    </span>
                  )}
                  {(recData.parsed_intent.negated_attributes || []).map((n) => (
                    <span key={n} className="intent-chip neg">
                      Excluded: {n}
                    </span>
                  ))}
                  {(recData.parsed_intent.negated_colors || []).map((c) => (
                    <span key={c} className="intent-chip neg">
                      Excluded color: {c}
                    </span>
                  ))}
                </div>
              )}

              {/* Main Dashboard Split Grid */}
              <div className="dashboard-grid">
                {/* Left: Recommended for You */}
                <section className="section-card">
                  <div className="section-header">
                    <h2 className="section-title">
                      <Sparkles size={18} color="var(--accent-pink)" />
                      Recommended for You
                    </h2>
                    <button
                      className="btn-soft"
                      onClick={() => setActiveTab("browse")}
                    >
                      View All <ChevronRight size={14} />
                    </button>
                  </div>

                  {loadingRecs ? (
                    <div style={{ padding: 24, textAlign: "center", color: "var(--text-muted)" }}>
                      Running Constraint-Aware AI Recommendation...
                    </div>
                  ) : (
                    <div className="product-grid">
                      {(recData.items || []).slice(0, 6).map((item) => (
                        <ProductCard
                          key={item.product.id}
                          item={item}
                          rentalDays={rentalDays}
                          isWishlisted={wishlistIds.has(item.product.id)}
                          onToggleWishlist={handleToggleWishlist}
                          onBook={(p, sz) =>
                            setBookingModal({ product: p, defaultSize: sz || sizePred?.recommended_size })
                          }
                          onViewOutfit={(pid) => {
                            loadOutfit(pid, rentalDays);
                            setOutfitModalOpen(true);
                          }}
                          onViewAlternatives={(p) => setAltModalProduct(p)}
                          onViewDetail={(p) => setDetailProductId(p.id)}
                          onDislike={handleDislike}
                        />
                      ))}
                    </div>
                  )}
                </section>

                {/* Right: Complete Outfit + AI Size Recommendation */}
                <div className="right-stack">
                  {/* Complete Outfit Recommendation Widget */}
                  <section className="section-card">
                    <div className="section-header">
                      <h3 className="section-title">
                        <Sparkles size={16} color="var(--accent-pink)" />
                        Complete Outfit Recommendation
                      </h3>
                      {outfitData?.hero && (
                        <button
                          className="btn-soft"
                          style={{ padding: "4px 9px", fontSize: 11.5 }}
                          onClick={() => setOutfitModalOpen(true)}
                        >
                          View All →
                        </button>
                      )}
                    </div>

                    {outfitData?.hero ? (
                      <>
                        <div className="outfit-grid">
                          <img
                            className="outfit-hero-img"
                            src={outfitData.hero.image_url}
                            alt={outfitData.hero.name}
                          />
                          <div className="outfit-mini-grid">
                            {(outfitData.pieces || []).slice(0, 4).map((pc) => (
                              <div key={pc.product.id} className="outfit-mini-tile" title={pc.product.name}>
                                <img src={pc.product.image_url} alt={pc.product.name} />
                                <span>{pc.product.sub_category}</span>
                              </div>
                            ))}
                          </div>
                        </div>
                        <div style={{ fontSize: 13, marginBottom: 10 }}>
                          Perfect match for your{" "}
                          <strong>{outfitData.hero.occasion} occasion</strong> —{" "}
                          <span style={{ color: "#16794b", fontWeight: 700 }}>
                            ₹{Number(outfitData.discounted_bundle_price).toLocaleString("en-IN")} bundle
                          </span>
                        </div>
                        <button
                          className="btn-primary"
                          style={{ width: "100%" }}
                          onClick={() => setOutfitModalOpen(true)}
                        >
                          View Complete Outfit
                        </button>
                      </>
                    ) : (
                      <div style={{ fontSize: 13, color: "var(--text-muted)" }}>
                        Select any garment to generate a matching outfit look.
                      </div>
                    )}
                  </section>

                  {/* AI-Based Size Recommendation Widget */}
                  <section className="section-card">
                    <div className="section-header">
                      <h3 className="section-title">
                        <Ruler size={16} color="var(--accent-pink)" />
                        Size Recommendation
                      </h3>
                    </div>
                    <div className="size-widget-grid">
                      <div className="measurement-box">
                        <div style={{ fontWeight: 700, marginBottom: 6 }}>Your Measurements</div>
                        <div className="measurement-row">
                          <span>Height</span>
                          <strong>{profileDraft.height_cm} cm</strong>
                        </div>
                        <div className="measurement-row">
                          <span>Weight</span>
                          <strong>{profileDraft.weight_kg} kg</strong>
                        </div>
                        <div className="measurement-row">
                          <span>Bust</span>
                          <strong>{profileDraft.bust_cm} cm</strong>
                        </div>
                        <div className="measurement-row">
                          <span>Waist</span>
                          <strong>{profileDraft.waist_cm} cm</strong>
                        </div>
                        <div className="measurement-row">
                          <span>Hip</span>
                          <strong>{profileDraft.hip_cm} cm</strong>
                        </div>
                      </div>

                      <div className="recommended-size-box">
                        <div style={{ fontSize: 12, fontWeight: 600 }}>Recommended Size</div>
                        <div className="size-circle">{sizePred?.recommended_size || "M"}</div>
                        <div style={{ fontSize: 11.5, color: "var(--text-muted)", marginBottom: 8 }}>
                          {sizePred?.confidence || 93}% confidence fit for you.
                        </div>
                        <button
                          className="btn-outline"
                          style={{ width: "100%", fontSize: 11.5 }}
                          onClick={() => setSizeModalOpen(true)}
                        >
                          View Size Chart
                        </button>
                      </div>
                    </div>
                  </section>
                </div>
              </div>

              {/* Bottom Quick Action Cards (Slide 9) */}
              <section className="quick-actions-row">
                <div className="quick-card">
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 15, display: "flex", alignItems: "center", gap: 6 }}>
                      <Camera size={16} color="var(--accent-pink)" /> Image Search
                    </div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", margin: "4px 0 10px" }}>
                      Upload a photo + text refinement to find visually similar rentals.
                    </div>
                    <button className="btn-outline" onClick={() => setImageModalOpen(true)}>
                      Upload Image
                    </button>
                  </div>
                </div>

                <div className="quick-card">
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 15, display: "flex", alignItems: "center", gap: 6 }}>
                      <RefreshCw size={16} color="var(--accent-pink)" /> Smart Alternatives
                    </div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", margin: "4px 0 10px" }}>
                      Item booked or out of budget? Get instant available matches.
                    </div>
                    <button
                      className="btn-soft"
                      onClick={() => {
                        const bookedOrFirst =
                          allCatalog.find((p) => p.slug === "blush-rose-bridal-lehenga") ||
                          recData.items?.[0]?.product;
                        if (bookedOrFirst) setAltModalProduct(bookedOrFirst);
                      }}
                    >
                      View Alternatives
                    </button>
                  </div>
                </div>

                <div className="quick-card">
                  <div>
                    <div style={{ fontWeight: 700, fontSize: 15, display: "flex", alignItems: "center", gap: 6 }}>
                      <Calendar size={16} color="var(--accent-pink)" /> Rental Booking
                    </div>
                    <div style={{ fontSize: 12, color: "var(--text-muted)", margin: "4px 0 10px" }}>
                      Select dates, verify stock in real time, and confirm your outfit.
                    </div>
                    <button
                      className="btn-soft"
                      onClick={() => {
                        const firstAvail = recData.items?.find((it) => it.is_available);
                        if (firstAvail) {
                          setBookingModal({
                            product: firstAvail.product,
                            defaultSize: firstAvail.recommended_size || sizePred?.recommended_size,
                          });
                        }
                      }}
                    >
                      Book Now
                    </button>
                  </div>
                </div>
              </section>
            </>
          )}

          {activeTab === "browse" && (
            <section className="section-card">
              <div className="section-header">
                <h2 className="section-title">
                  <ShoppingBag size={18} color="var(--accent-pink)" />
                  Full Fashion Rental Catalog ({catalogTotal.toLocaleString("en-IN")} items)
                </h2>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {["All", "Dresses", "Ethnic", "Menswear", "Outerwear", "Footwear", "Accessories"].map((cat) => {
                    const cnt = cat === "All"
                      ? Object.values(categoryCounts).reduce((a, b) => a + b, 0) || catalogTotal
                      : categoryCounts[cat];
                    return (
                      <button
                        key={cat}
                        className={browseCategory === cat ? "btn-primary" : "btn-outline"}
                        style={{ padding: "6px 12px", fontSize: 12 }}
                        onClick={() => {
                          setBrowseCategory(cat);
                          loadCatalogPage(1, cat, searchText);
                        }}
                      >
                        {cat}{cnt ? ` (${cnt})` : ""}
                      </button>
                    );
                  })}
                </div>
              </div>
              <div className="product-grid">
                {allCatalog.map((p) => (
                    <ProductCard
                      key={p.id}
                      item={{ product: p, effective_price: p.rental_price_3d, is_available: true, recommended_size: sizePred?.recommended_size }}
                      rentalDays={rentalDays}
                      isWishlisted={wishlistIds.has(p.id)}
                      onToggleWishlist={handleToggleWishlist}
                      onBook={(prod, sz) => setBookingModal({ product: prod, defaultSize: sz })}
                      onViewOutfit={(pid) => {
                        loadOutfit(pid, rentalDays);
                        setOutfitModalOpen(true);
                      }}
                      onViewAlternatives={(prod) => setAltModalProduct(prod)}
                      onViewDetail={(prod) => setDetailProductId(prod.id)}
                    />
                  ))}
              </div>
              <div
                style={{
                  display: "flex",
                  alignItems: "center",
                  justifyContent: "space-between",
                  marginTop: 18,
                  paddingTop: 14,
                  borderTop: "1px solid var(--border-light)",
                }}
              >
                <button
                  className="btn-outline"
                  disabled={catalogPage <= 1}
                  onClick={() => loadCatalogPage(catalogPage - 1, browseCategory, searchText)}
                >
                  ← Previous
                </button>
                <span style={{ fontSize: 13, fontWeight: 600, color: "var(--text-muted)" }}>
                  Page {catalogPage} of {catalogTotalPages} ({catalogTotal.toLocaleString("en-IN")} total items)
                </span>
                <button
                  className="btn-primary"
                  disabled={catalogPage >= catalogTotalPages}
                  onClick={() => loadCatalogPage(catalogPage + 1, browseCategory, searchText)}
                >
                  Next →
                </button>
              </div>
            </section>
          )}

          {(activeTab === "bookings" || activeTab === "history") && (
            <section className="section-card">
              <div className="section-header">
                <h2 className="section-title">
                  <Calendar size={18} color="var(--accent-pink)" />
                  {activeTab === "bookings" ? "My Active Bookings" : "Complete Rental History"}
                </h2>
              </div>
              {!user ? (
                <button className="btn-primary" onClick={() => setAuthModalOpen(true)}>
                  Sign In to View Bookings
                </button>
              ) : (activeTab === "bookings" ? activeBookings : bookings).length === 0 ? (
                <p style={{ color: "var(--text-muted)", fontSize: 13.5 }}>
                  No bookings found in this view.
                </p>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                  {(activeTab === "bookings" ? activeBookings : bookings).map((b) => (
                    <div
                      key={b.id}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        gap: 14,
                        border: "1px solid var(--border-light)",
                        borderRadius: 14,
                        padding: 12,
                      }}
                    >
                      <img
                        src={b.product?.image_url}
                        alt={b.product?.name}
                        style={{ width: 68, height: 85, objectFit: "contain", background: "#f9f5f3", borderRadius: 10 }}
                      />
                      <div style={{ flex: 1 }}>
                        <div style={{ fontWeight: 700, fontSize: 15 }}>{b.product?.name}</div>
                        <div style={{ fontSize: 12.5, color: "var(--text-muted)" }}>
                          Size: <strong>{b.size}</strong> • {b.start_date} to {b.end_date} ({b.duration_days} days)
                        </div>
                        <div style={{ fontSize: 13, fontWeight: 700, marginTop: 4 }}>
                          ₹ {Number(b.total_price).toLocaleString("en-IN")} •{" "}
                          <span style={{ textTransform: "capitalize", color: b.status === "confirmed" ? "#16794b" : "#6c6a7c" }}>
                            {b.status}
                          </span>
                        </div>
                      </div>
                      {b.status === "confirmed" && (
                        <button
                          className="btn-outline"
                          onClick={async () => {
                            await api.cancelBooking(b.id);
                            notify("Booking cancelled and inventory released.");
                            loadUserExtras();
                            runSearch();
                          }}
                        >
                          Cancel Booking
                        </button>
                      )}
                      {b.status === "completed" && (
                        <button
                          className="btn-soft"
                          onClick={() => setDetailProductId(b.product_id)}
                        >
                          Rate Fit & Review
                        </button>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}

          {activeTab === "wishlist" && (
            <section className="section-card">
              <div className="section-header">
                <h2 className="section-title">
                  <Heart size={18} color="var(--accent-pink)" /> My Wishlist
                </h2>
              </div>
              {wishlistProducts.length === 0 ? (
                <p style={{ color: "var(--text-muted)", fontSize: 13.5 }}>
                  Your wishlist is empty. Click the heart icon on any outfit to save it!
                </p>
              ) : (
                <div className="product-grid">
                  {wishlistProducts.map((p) => (
                    <ProductCard
                      key={p.id}
                      item={{ product: p, effective_price: p.rental_price_3d, is_available: true, recommended_size: sizePred?.recommended_size }}
                      rentalDays={rentalDays}
                      isWishlisted={true}
                      onToggleWishlist={handleToggleWishlist}
                      onBook={(prod, sz) => setBookingModal({ product: prod, defaultSize: sz })}
                      onViewOutfit={(pid) => {
                        loadOutfit(pid, rentalDays);
                        setOutfitModalOpen(true);
                      }}
                      onViewDetail={(prod) => setDetailProductId(prod.id)}
                    />
                  ))}
                </div>
              )}
            </section>
          )}

          {activeTab === "profile" && (
            <section className="section-card" style={{ maxWidth: 760 }}>
              <div className="mobile-only-links">
                <button className="btn-soft" onClick={() => setActiveTab("wishlist")}>
                  <Heart size={14} /> Wishlist ({wishlistProducts.length})
                </button>
                <button className="btn-soft" onClick={() => setActiveTab("history")}>
                  <History size={14} /> Rental History
                </button>
                {user?.role === "admin" && (
                  <button className="btn-soft" onClick={() => setActiveTab("admin")}>
                    <ShieldCheck size={14} /> Admin Dashboard
                  </button>
                )}
              </div>
              <div className="section-header">
                <h2 className="section-title">
                  <Settings size={18} color="var(--accent-pink)" /> My Body Measurements & Style Profile
                </h2>
              </div>
              <div className="modal-two-col" style={{ marginBottom: 16 }}>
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
                      value={profileDraft[key]}
                      onChange={(e) =>
                        setProfileDraft({ ...profileDraft, [key]: Number(e.target.value) })
                      }
                    />
                  </div>
                ))}
                <div className="filter-field">
                  <label>Fit Preference</label>
                  <select
                    value={profileDraft.fit_preference}
                    onChange={(e) =>
                      setProfileDraft({ ...profileDraft, fit_preference: e.target.value })
                    }
                  >
                    <option value="slim">Slim</option>
                    <option value="regular">Regular</option>
                    <option value="relaxed">Relaxed</option>
                  </select>
                </div>
                <div className="filter-field">
                  <label>Preferred Style</label>
                  <select
                    value={profileDraft.preferred_style}
                    onChange={(e) =>
                      setProfileDraft({ ...profileDraft, preferred_style: e.target.value })
                    }
                  >
                    <option>Traditional</option>
                    <option>Royal</option>
                    <option>Contemporary</option>
                    <option>Minimalist</option>
                    <option>Bohemian</option>
                  </select>
                </div>
              </div>
              <div style={{ display: "flex", gap: 10 }}>
                <button
                  className="btn-primary"
                  onClick={() => handleSaveMeasurements(profileDraft)}
                >
                  Save Profile & Recalculate AI Size
                </button>
                <button className="btn-outline" onClick={() => setSizeModalOpen(true)}>
                  Open Interactive Size Chart
                </button>
              </div>
            </section>
          )}

          {activeTab === "stylist" && (
            <StylistChatView
              onBook={(p, sz) => setBookingModal({ product: p, defaultSize: sz })}
              onViewOutfit={(pid) => {
                loadOutfit(pid, rentalDays);
                setOutfitModalOpen(true);
              }}
            />
          )}

          {activeTab === "admin" && user?.role === "admin" && (
            <AdminView
              onNotify={notify}
              onProductCreated={async () => {
                const cat = await api.getProducts();
                setAllCatalog(cat.items || []);
                runSearch();
              }}
            />
          )}
        </main>
      </div>

      {/* Modals */}
      {bookingModal && (
        <BookingModal
          product={bookingModal.product}
          defaultSize={bookingModal.defaultSize}
          defaultDays={rentalDays}
          user={user}
          onClose={() => setBookingModal(null)}
          onBooked={handleBooked}
          onOpenAlternatives={(p) => setAltModalProduct(p)}
          onOpenAuth={() => {
            setBookingModal(null);
            setAuthModalOpen(true);
          }}
        />
      )}

      {imageModalOpen && (
        <ImageSearchModal
          rentalDays={rentalDays}
          onClose={() => setImageModalOpen(false)}
          onBook={(p) => setBookingModal({ product: p, defaultSize: sizePred?.recommended_size })}
        />
      )}

      {altModalProduct && (
        <AlternativesModal
          targetProduct={altModalProduct}
          maxBudget={budgetBounds(budgetPreset).max_budget}
          size={sizeFilter}
          rentalDays={rentalDays}
          onClose={() => setAltModalProduct(null)}
          onBook={(p) => setBookingModal({ product: p, defaultSize: sizePred?.recommended_size })}
        />
      )}

      {outfitModalOpen && (
        <CompleteOutfitModal
          outfit={outfitData}
          rentalDays={rentalDays}
          onClose={() => setOutfitModalOpen(false)}
          onBookHero={(p) => setBookingModal({ product: p, defaultSize: sizePred?.recommended_size })}
          onBookBundle={handleBookBundle}
        />
      )}

      {sizeModalOpen && (
        <SizeChartModal
          initialMeasurements={profileDraft}
          user={user}
          onClose={() => setSizeModalOpen(false)}
          onSaveProfile={handleSaveMeasurements}
        />
      )}

      {detailProductId && (
        <ProductDetailModal
          productId={detailProductId}
          user={user}
          onClose={() => setDetailProductId(null)}
          onBook={(p) => setBookingModal({ product: p, defaultSize: sizePred?.recommended_size })}
          onOpenOutfit={(pid) => {
            loadOutfit(pid, rentalDays);
            setOutfitModalOpen(true);
          }}
        />
      )}

      {authModalOpen && (
        <AuthModal
          onClose={() => setAuthModalOpen(false)}
          onSuccess={handleAuthSuccess}
        />
      )}

      {toast && (
        <div className={`toast-banner ${toast.isError ? "error" : ""}`}>
          {toast.msg}
        </div>
      )}

      {/* Sticky Mobile Bottom Navigation (Amazon / Flipkart Style) */}
      <nav className="mobile-bottom-nav">
        <button
          className={`mobile-nav-btn ${activeTab === "home" ? "active" : ""}`}
          onClick={() => setActiveTab("home")}
        >
          <Home size={19} />
          <span>Home</span>
        </button>
        <button
          className={`mobile-nav-btn ${activeTab === "browse" ? "active" : ""}`}
          onClick={() => setActiveTab("browse")}
        >
          <ShoppingBag size={19} />
          <span>Browse</span>
        </button>
        <button
          className={`mobile-nav-btn ${activeTab === "stylist" ? "active" : ""}`}
          onClick={() => setActiveTab("stylist")}
        >
          <Sparkles size={19} />
          <span>AI Stylist</span>
        </button>
        <button
          className={`mobile-nav-btn ${activeTab === "bookings" ? "active" : ""}`}
          onClick={() => setActiveTab("bookings")}
        >
          <Calendar size={19} />
          <span>Bookings</span>
          {activeBookings.length > 0 && (
            <span className="mobile-nav-badge">{activeBookings.length}</span>
          )}
        </button>
        <button
          className={`mobile-nav-btn ${
            ["profile", "wishlist", "history", "admin"].includes(activeTab) ? "active" : ""
          }`}
          onClick={() => setActiveTab("profile")}
        >
          <UserIcon size={19} />
          <span>Account</span>
        </button>
      </nav>
    </div>
  );
}
