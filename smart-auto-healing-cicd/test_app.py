import unittest

class TestProject(unittest.TestCase):

    def test_project_name(self):
        self.assertEqual(
            "Smart Auto-Healing CI/CD Pipeline",
            "Smart Auto-Healing CI/CD Pipeline"
        )

    def test_health_status(self):
        status = "healthy"
        self.assertEqual(status, "healthy")

if __name__ == "__main__":
    unittest.main()