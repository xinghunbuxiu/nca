import unittest


class RepositoryBaselineTests(unittest.TestCase):
    def test_package_imports_without_optional_dependencies(self):
        import nca

        self.assertTrue(hasattr(nca, "__doc__"))


if __name__ == "__main__":
    unittest.main()
