from django.contrib.auth import get_user_model
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase


class InventoryApiTests(APITestCase):
    def setUp(self):
        user = get_user_model().objects.create_user("owner", password="pass12345")
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token.key}")

    def make(self, **kw):
        data = {"name": "Milk", "category": "kirana", "unit": "L", "full_stock": 20, "refill_level": 5, "price": 56}
        data.update(kw)
        r = self.client.post("/api/items/", data, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def test_requires_login(self):
        self.client.credentials()
        self.assertEqual(self.client.get("/api/items/").status_code, 401)

    def test_status_colours(self):
        item = self.make()
        self.assertEqual(item["status"], "green")
        r = self.client.post(f"/api/items/{item['id']}/use/", {"quantity": 6}, format="json").json()
        self.assertEqual(r["status"], "yellow")
        r = self.client.post(f"/api/items/{item['id']}/use/", {"quantity": 10}, format="json").json()
        self.assertEqual(r["status"], "red")
        r = self.client.post(f"/api/items/{item['id']}/refill/").json()
        self.assertEqual(r["status"], "green")

    def test_actual_vs_system_and_validation(self):
        item = self.make()
        r = self.client.post(f"/api/items/{item['id']}/use/", {"quantity": 4}, format="json").json()
        self.assertEqual(r["system_remaining"], 16)
        r = self.client.post(f"/api/items/{item['id']}/count/", {"actual": 14}, format="json").json()
        self.assertEqual(r["actual"], 14)
        bad = self.client.post(f"/api/items/{item['id']}/use/", {"quantity": "abc"}, format="json")
        self.assertEqual(bad.status_code, 400)

    def test_monthly_report_and_delete(self):
        item = self.make(price=10)
        self.client.post(f"/api/items/{item['id']}/use/", {"quantity": 3}, format="json")
        rep = self.client.get("/api/report/").json()
        self.assertEqual(rep["rows"][0]["quantity"], 3)
        self.assertEqual(rep["total_cost"], 30)
        self.assertEqual(self.client.get("/api/report/?month=bad").status_code, 400)
        self.assertEqual(self.client.delete(f"/api/items/{item['id']}/").status_code, 204)


class PackAndEditTests(InventoryApiTests):
    def test_pack_size_cost_and_edit(self):
        # 12 packs x 2.5 kg = 30 kg full stock, Rs 100 per pack
        item = self.make(name="Fries", unit="kg", pack_size=2.5, full_stock=30, refill_level=5, price=100)
        self.assertEqual(item["pack_size"], 2.5)
        self.client.post(f"/api/items/{item['id']}/use/", {"quantity": 5}, format="json")  # 2 packs
        rep = self.client.get("/api/report/").json()
        row = [r for r in rep["rows"] if r["name"] == "Fries"][0]
        self.assertEqual(row["cost"], 200)
        r = self.client.patch(f"/api/items/{item['id']}/", {"name": "Fries 2.5", "full_stock": 40}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["system_remaining"], 35)
        bad = self.client.patch(f"/api/items/{item['id']}/", {"pack_size": 0}, format="json")
        self.assertEqual(bad.status_code, 400)


class AdjustTests(InventoryApiTests):
    def test_plus_minus_buttons(self):
        item = self.make(name="Milk", unit="L", full_stock=10, refill_level=2, price=50)
        url = f"/api/items/{item['id']}/adjust/"
        r = self.client.post(url, {"delta": 0.5}, format="json").json()
        self.assertEqual(r["system_remaining"], 10.5)
        self.assertEqual(r["status"], "green")
        r = self.client.post(url, {"delta": -0.5}, format="json").json()
        r = self.client.post(url, {"delta": -0.5}, format="json").json()
        self.assertEqual(r["system_remaining"], 9.5)
        self.assertEqual(r["status"], "yellow")
        rep = self.client.get("/api/report/").json()  # only the two minus presses count as usage
        self.assertEqual(rep["rows"][0]["quantity"], 1)
        self.client.post(url, {"delta": -50}, format="json")  # clamps at 0
        r = self.client.post(url, {"delta": -0.5}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.client.post(url, {"delta": 0}, format="json").status_code, 400)


class RegisterTests(APITestCase):
    def post(self, **kw):
        data = {"username": "staff1", "password": "Strong#Pass99"}
        data.update(kw)
        return self.client.post("/api/auth/register/", data, format="json")

    def test_register_flow(self):
        self.assertEqual(self.post(username="a b").status_code, 400)
        self.assertEqual(self.post(password="123").status_code, 400)
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertIn("token", r.json())
        self.assertEqual(self.post().status_code, 400)  # duplicate username
        login = self.client.post("/api/auth/login/", {"username": "staff1", "password": "Strong#Pass99"}, format="json")
        self.assertEqual(login.status_code, 200)
