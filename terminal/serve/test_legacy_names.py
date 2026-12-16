import os
import unittest
from unittest import mock

from serve.server_parts.legacy_names import adopt_environment, with_new_names


class LegacyNames(unittest.TestCase):
    def test_an_old_name_counts_where_the_new_one_is_not_set(self):
        self.assertEqual(with_new_names({"STRATA_A": "1", "STRATA_B": "2", "QUASAR_B": "3", "PATH": "x"}),
                         {"QUASAR_A": "1", "QUASAR_B": "3", "PATH": "x"})

    def test_the_environment_of_the_process(self):
        with mock.patch.dict(os.environ, {"STRATA_A": "1", "STRATA_B": "2", "QUASAR_B": "3"}, clear=True):
            adopt_environment()
            self.assertEqual((os.environ["QUASAR_A"], os.environ["QUASAR_B"]), ("1", "3"))

    def test_places_of_the_other_installation_are_not_taken(self):
        with mock.patch.dict(os.environ, {"STRATA_DATA_DIR": "x", "STRATA_COMPONENTS_DIR": "y"}, clear=True):
            adopt_environment()
            self.assertNotIn("QUASAR_DATA_DIR", os.environ)
            self.assertNotIn("QUASAR_COMPONENTS_DIR", os.environ)


if __name__ == "__main__":
    unittest.main()
