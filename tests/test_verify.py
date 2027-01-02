import os, unittest
from unittest import mock

from scripts import verify


class Images(unittest.TestCase):
    def test_stacks_are_never_tested_on_images_of_another_checkout(self):
        with mock.patch.dict(os.environ, clear=True), mock.patch.object(verify.subprocess, "run") as run:
            verify.prepare(["unit"])
            run.assert_not_called()
            run.return_value.returncode = 0
            verify.prepare(["e2e"])
            self.assertEqual((run.call_args[0][0][-1], os.environ["JARVIS_TAG"]), ("build", "verify"))
            run.return_value.returncode = 1
            with self.assertRaisesRegex(SystemExit, "nothing was verified"):
                verify.prepare(["native"])


if __name__ == "__main__":
    unittest.main()
