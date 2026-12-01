# StyleRent — AI-Based Fashion Rental & Personalized Outfit Recommendation System

An end-to-end full-stack web platform implementing all 11 modules from the Major Project Specification (**React + Vite**, **FastAPI**, **MySQL / SQLite**) combined with the **AMMR (Agentic Mixed-Modality Refinement)** concepts from the base paper (*Deldjoo, Rafiee, Ravanbakhsh, 2025*).

---

## Implemented Modules & AI Capabilities

1. **User Management & Body Measurement Profiles** — JWT authentication (`Customer` & `Admin` roles), style/color/occasion preferences, and anthropometric body measurements (`height`, `weight`, `bust`, `waist`, `hip`, `fit_preference`).
2. **Fashion Product & Inventory Management** — 21 seeded rental items (ethnic wear, western dresses, footwear, jewelry, clutches, blouses) with auto-generated studio PNG garment assets in `backend/static/images/`.
3. **Fashion Search & AMMR Query Analysis** (`backend/app/ai/query_analyzer.py`) — Translates natural-language and colloquial requests (e.g., *"Bridgerton vibes under 4000"*, *"sangeet look"*, *"no stripes"*) into structured constraints, budgets, and explicit negations.
4. **Constraint-Aware Recommendation + Dual Memory** (`backend/app/ai/recommender.py`) — Jointly evaluates occasion, category, size, color, style, budget, rental duration, date availability, and user session feedback (`like` / `reject`).
5. **AI-Based Size Recommendation** (`backend/app/ai/size_recommender.py`) — Weighted Gaussian RBF anthropometric fit scoring (`XS`–`XXL`) adjusted for garment cut and historical renter `fit_feedback` reviews, with confidence percentages and full size chart.
6. **Complete Outfit Recommendation** — Curates a matching ensemble (Blouse/Layer, Jewelry, Clutch, Footwear) around any hero garment with a 10% bundle discount and total CO₂ savings.
7. **Image-Based & Mixed-Modality Fashion Search** (`backend/app/ai/image_search.py`) — Extracts disentangled visual subspaces (`HSV color histogram`, `spatial silhouette grid`, `texture gradient energy`) via Pillow + NumPy, and composes image queries with text refinements (e.g., *"same silhouette, in green, under 3500"*).
8. **Smart Alternative Recommendation** — Suggests available, in-budget, stylistically similar alternatives when an item is booked on selected dates, unavailable in the user's size, or over budget.
9. **Availability & Conflict-Free Rental Management** — Real-time date-overlap stock verification preventing double-booking (`HTTP 409` conflict with instant jump to Smart Alternatives).
10. **Rental Booking, Wishlist & Reviews** — Duration-adjusted pricing, booking/cancellation, wishlist saving, and fit-aware star reviews.
11. **Multi-Turn Agentic Fashion Stylist & Admin Reports** (`backend/app/ai/stylist_agent.py`) — Conversational stylist executing the `Thought → Action → Critic → Speak` loop, plus an Admin Dashboard with revenue, sustainability CO₂ impact, occasion breakdown, and new inventory creation.

---

## Quick Start

### 1. Backend (FastAPI)
```bash
PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --reload --port 8000
```
- API Docs: `http://127.0.0.1:8000/docs`
- Uses local SQLite (`backend/stylerent.db`) out of the box. To use **MySQL** (per Slide 10), run [backend/schema.sql](backend/schema.sql) and set:
  ```bash
  export DATABASE_URL="mysql+pymysql://root:password@localhost:3306/stylerent"
  ```

### 2. Frontend (React + Vite)
```bash
npm --prefix frontend run dev
```
- App URL: `http://127.0.0.1:5173`

### 3. Demo Accounts
- **Customer (Sarah):** `sarah@stylerent.com` / `sarah123` (auto-signed in on first visit)
- **Admin:** `admin@stylerent.com` / `admin123`

### 4. Run Automated Tests
```bash
PYTHONPATH=backend backend/.venv/bin/pytest backend/tests/test_api.py -v
```

---

## Live Deployment & Automatic Updates (CI/CD)

The project includes a production multi-stage [Dockerfile](Dockerfile), [render.yaml](render.yaml) Blueprint, and GitHub Actions workflow ([.github/workflows/ci.yml](.github/workflows/ci.yml)) so any code change pushed to `main` automatically runs tests and updates the live hosted site:

1. **Push to GitHub:**
   ```bash
   cd /Users/dev/CS/Projects/AI_Based_FashionRental_SuggestionSystem
   git init -b main
   git add .
   git commit -m "Initial StyleRent full-stack app"
   gh auth login
   gh repo create stylerent-ai --public --source=. --remote=origin --push
   ```
2. **Deploy Live on Render (Auto-Deploys on Every Push):**
   - Go to [https://dashboard.render.com/blueprints](https://dashboard.render.com/blueprints) → **New Blueprint Instance**.
   - Select your `stylerent-ai` GitHub repo. Render automatically reads `render.yaml` to provision:
     - `stylerent-ai` Docker Web Service (serves both React UI and FastAPI backend at one public `https://*.onrender.com` URL)
     - `stylerent-db` Managed PostgreSQL database (persists users, bookings, and reviews across redeploys)
   - Whenever you develop a new version locally and run `git push origin main`, GitHub Actions runs tests and Render automatically rebuilds and updates the live app.
