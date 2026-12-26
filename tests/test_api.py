import unittest

from fastapi.testclient import TestClient

from app.main import app


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

    def test_power(self):
        response = self.client.post(
            "/power",
            json={"baseline_rate": 0.10, "relative_lift": 0.05, "alpha": 0.05, "power": 0.8},
        )
        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()["sample_size_per_arm"], 0)

    def test_analyze_raw_and_cuped(self):
        control = [10.0, 11.0, 9.0, 10.5]
        treatment = [12.0, 11.5, 13.0, 12.5]
        pre_control = [9.0, 10.0, 8.5, 9.5]
        pre_treatment = [9.5, 10.0, 9.0, 10.2]
        response = self.client.post(
            "/analyze",
            json={
                "control": control,
                "treatment": treatment,
                "pre_experiment": pre_control + pre_treatment,
            },
        )
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertIn("raw", body)
        self.assertIn("cuped", body)
        self.assertEqual(body["n_control"], 4)

    def test_analyze_rejects_mismatched_covariate(self):
        response = self.client.post(
            "/analyze",
            json={"control": [1, 2, 3], "treatment": [2, 3, 4], "pre_experiment": [1, 2]},
        )
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
