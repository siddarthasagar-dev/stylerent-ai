import io
from datetime import date, timedelta
from fastapi.testclient import TestClient
from PIL import Image

from app.main import app


def test_full_stylerent_workflow():
    with TestClient(app) as client:
        # 1. Health check
        res = client.get("/api/health")
        assert res.status_code == 200
        assert res.json()["status"] == "ok"

        # 2. Login as seeded user Sarah
        login_res = client.post(
            "/api/auth/login",
            json={"email": "sarah@stylerent.com", "password": "sarah123"},
        )
        assert login_res.status_code == 200
        token = login_res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # 3. Constraint-Aware Recommendation (Wedding + Traditional + Budget <= 3500)
        search_res = client.post(
            "/api/recommendations/search",
            json={
                "occasion": "Wedding",
                "style": "Traditional",
                "max_budget": 3500,
                "rental_days": 3,
            },
            headers=headers,
        )
        assert search_res.status_code == 200
        items = search_res.json()["items"]
        assert len(items) > 0
        assert items[0]["recommended_size"] in ("S", "M", "L")

        # 4. AMMR Query Analysis: Colloquialism & Negation ("Bridgerton vibes under 4500 no stripes")
        ammr_res = client.post(
            "/api/recommendations/search",
            json={"query": "Bridgerton vibes under 4500 no stripes"},
            headers=headers,
        )
        assert ammr_res.status_code == 200
        parsed = ammr_res.json()["parsed_intent"]
        assert parsed["style"] == "Royal"
        assert parsed["max_budget"] == 4500.0
        assert "stripe" in parsed["negated_attributes"]

        # 5. AI-Based Size Recommendation (Sarah's Slide 9 measurements -> M)
        size_res = client.post(
            "/api/recommendations/size",
            json={
                "height_cm": 165,
                "weight_kg": 58,
                "bust_cm": 88,
                "waist_cm": 72,
                "hip_cm": 96,
                "fit_preference": "regular",
            },
        )
        assert size_res.status_code == 200
        assert size_res.json()["recommended_size"] == "M"

        # 6. Complete Outfit Recommendation
        hero_id = items[0]["product"]["id"]
        outfit_res = client.get(f"/api/recommendations/outfit?product_id={hero_id}")
        assert outfit_res.status_code == 200
        outfit_data = outfit_res.json()
        assert len(outfit_data["pieces"]) >= 3
        assert outfit_data["discounted_bundle_price"] < outfit_data["total_bundle_price"]

        # 7. Image-Based + Mixed-Modality Fashion Search
        buf = Image.new("RGB", (96, 128), (122, 22, 54))  # Maroon test swatch
        img_bytes = io.BytesIO()
        buf.save(img_bytes, format="PNG")
        img_bytes.seek(0)

        img_res = client.post(
            "/api/recommendations/image-search",
            files={"image": ("query.png", img_bytes, "image/png")},
            data={"text_delta": "wedding under 3600", "rental_days": "3"},
        )
        assert img_res.status_code == 200
        assert len(img_res.json()["items"]) > 0

        # 8. Smart Alternative Recommendation (on booked Blush Rose Bridal Lehenga)
        products = client.get("/api/products").json()["items"]
        blush = next(p for p in products if p["slug"] == "blush-rose-bridal-lehenga")
        alt_res = client.get(
            f"/api/recommendations/alternatives/{blush['id']}?size=M&max_budget=3600"
        )
        assert alt_res.status_code == 200
        alts = alt_res.json()["alternatives"]
        assert len(alts) > 0
        assert all(a["effective_price"] <= 3600 for a in alts)

        # 9. Availability Conflict Prevention (double-booking Blush Rose Size M on tomorrow's booked dates -> 409)
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        conflict_res = client.post(
            "/api/bookings",
            json={"product_id": blush["id"], "size": "M", "start_date": tomorrow, "duration_days": 3},
            headers=headers,
        )
        assert conflict_res.status_code == 409

        # 10. Successful Booking + Cancellation
        far_date = (date.today() + timedelta(days=25)).isoformat()
        book_res = client.post(
            "/api/bookings",
            json={"product_id": hero_id, "size": "M", "start_date": far_date, "duration_days": 3},
            headers=headers,
        )
        assert book_res.status_code == 201
        booking_id = book_res.json()["booking"]["id"]

        cancel_res = client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)
        assert cancel_res.status_code == 200
        assert cancel_res.json()["status"] == "cancelled"

        # 11. Agentic Stylist Multi-Turn Chat
        chat_res = client.post(
            "/api/stylist/chat",
            json={"message": "Give me a royal wedding look under 4000 with complete outfit", "session_id": "t1"},
            headers=headers,
        )
        assert chat_res.status_code == 200
        assert "agent_trace" in chat_res.json()
        assert len(chat_res.json()["recommendations"]) > 0

        # 12. Admin Dashboard Reports
        admin_login = client.post(
            "/api/auth/login",
            json={"email": "admin@stylerent.com", "password": "admin123"},
        )
        admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
        rep_res = client.get("/api/admin/reports", headers=admin_headers)
        assert rep_res.status_code == 200
        assert rep_res.json()["total_products"] >= 18
