import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).parent.parent


class InstallerIntegrationTests(unittest.TestCase):
    def test_install_upgrade_and_safe_uninstall_preserve_user_data(self):
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            env = os.environ.copy()
            env.update({
                "HOME": str(base / "home"),
                "XDG_DATA_HOME": str(base / "xdg"),
                "EDUASSET_INSTALL_DIR": str(base / "installed-app"),
            })
            Path(env["HOME"]).mkdir()
            subprocess.run([str(ROOT / "install.sh")], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
            target = Path(env["EDUASSET_INSTALL_DIR"])
            self.assertTrue((target / "launch-english.sh").is_file())
            self.assertTrue((Path(env["XDG_DATA_HOME"]) / "applications/eduasset.desktop").is_file())
            self.assertTrue((target / "data/eduasset.sqlite").is_file())

            (target / "backups").mkdir(exist_ok=True)
            (target / "backups/user-backup-marker.txt").write_text("keep", encoding="utf-8")
            (target / "data/user-data-marker.txt").write_text("keep", encoding="utf-8")
            subprocess.run([str(ROOT / "install.sh")], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
            self.assertEqual((target / "backups/user-backup-marker.txt").read_text(), "keep")
            self.assertEqual((target / "data/user-data-marker.txt").read_text(), "keep")

            subprocess.run([str(ROOT / "uninstall.sh")], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
            self.assertFalse((Path(env["XDG_DATA_HOME"]) / "applications/eduasset.desktop").exists())
            self.assertTrue((target / "data/eduasset.sqlite").is_file())
            self.assertEqual((target / "data/user-data-marker.txt").read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
