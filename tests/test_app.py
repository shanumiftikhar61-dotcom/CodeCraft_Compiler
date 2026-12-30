import unittest

from app import app


class FlaskAppTests(unittest.TestCase):
    def setUp(self):
        app.config["TESTING"] = True
        self.client = app.test_client()

    def test_homepage_renders_compiler_controls(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"CodeCraft", response.data)
        self.assertIn(b"Compile program", response.data)

    def test_compile_endpoint_returns_real_phase_results(self):
        response = self.client.post("/api/compile", json={"source": "print(2 + 3);"})
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertTrue(result["success"])
        self.assertEqual(result["execution"]["output"], ["5"])
        self.assertTrue(result["tokens"])
        self.assertIn("print(5)", result["generated_code"])

    def test_compile_endpoint_rejects_missing_source(self):
        response = self.client.post("/api/compile", json={"code": "print(1);"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("source", response.get_json()["error"])

    def test_compile_endpoint_rejects_oversized_source(self):
        response = self.client.post("/api/compile", json={"source": " " * 20_001})
        self.assertEqual(response.status_code, 413)


if __name__ == "__main__":
    unittest.main()
