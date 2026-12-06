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


class RegisterTests(APITestCase):
    def post(self, **kw):
        data = {"username": "staff1", "password": "Strong#Pass99", "code": "cafe-code"}
        data.update(kw)
        return self.client.post("/api/auth/register/", data, format="json")

    def test_closed_without_code_env(self):
        with self.settings():
            import os
            os.environ.pop("SIGNUP_CODE", None)
            self.assertEqual(self.post().status_code, 403)

    def test_register_flow(self):
        import os
        os.environ["SIGNUP_CODE"] = "cafe-code"
        try:
            self.assertEqual(self.post(code="wrong").status_code, 403)
            self.assertEqual(self.post(username="a b").status_code, 400)
            self.assertEqual(self.post(password="123").status_code, 400)
            r = self.post()
            self.assertEqual(r.status_code, 201, r.content)
            self.assertIn("token", r.json())
            self.assertEqual(self.post().status_code, 400)  # duplicate username
            login = self.client.post("/api/auth/login/", {"username": "staff1", "password": "Strong#Pass99"}, format="json")
            self.assertEqual(login.status_code, 200)
        finally:
            os.environ.pop("SIGNUP_CODE", None)
