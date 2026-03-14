import unittest
import os
import json
import shutil
import tempfile
import stat
import subprocess
import fbasher

class TestFbasher(unittest.TestCase):
    def setUp(self):
        # Setup a temporary environment for testing
        self.test_dir = tempfile.mkdtemp()
        self.old_config_dir = fbasher.CONFIG_DIR
        self.old_config_file = fbasher.CONFIG_FILE
        self.old_scripts_dir = fbasher.SCRIPTS_DIR

        fbasher.CONFIG_DIR = os.path.join(self.test_dir, ".fbasher")
        fbasher.CONFIG_FILE = os.path.join(fbasher.CONFIG_DIR, "config.json")
        fbasher.SCRIPTS_DIR = os.path.join(fbasher.CONFIG_DIR, "scripts")

        fbasher.setup_environment()

    def tearDown(self):
        fbasher.unlock_scripts_folder()
        shutil.rmtree(self.test_dir)

        # Restore environment
        fbasher.CONFIG_DIR = self.old_config_dir
        fbasher.CONFIG_FILE = self.old_config_file
        fbasher.SCRIPTS_DIR = self.old_scripts_dir

    def test_config_parsing(self):
        test_config = {
            "F1": {
                "script_path": "/some/path/script.sh",
                "exec_dir": "/tmp"
            }
        }
        fbasher.save_config(test_config)
        loaded = fbasher.load_config()
        self.assertEqual(loaded, test_config)

    def test_folder_lock(self):
        # Unlock folder and create a test file
        fbasher.unlock_scripts_folder()
        test_file_path = os.path.join(fbasher.SCRIPTS_DIR, "test_file.txt")
        with open(test_file_path, "w") as f:
            f.write("test")

        # Lock folder
        fbasher.lock_scripts_folder()

        # Attempt to create another file (should fail with PermissionError)
        with self.assertRaises(PermissionError):
            with open(os.path.join(fbasher.SCRIPTS_DIR, "test_file_2.txt"), "w") as f:
                f.write("test")

        # Attempt to remove the file (should fail)
        with self.assertRaises(PermissionError):
             os.remove(test_file_path)

    def test_script_execution(self):
        # Create a test bash script that echoes "test_success"
        script_path = os.path.join(self.test_dir, "test.sh")
        with open(script_path, "w") as f:
            f.write("#!/bin/bash\necho 'test_success'")
        os.chmod(script_path, os.stat(script_path).st_mode | stat.S_IEXEC)

        # Mock config
        test_config = {
            "F1": {
                "script_path": script_path,
                "exec_dir": self.test_dir
            }
        }
        fbasher.save_config(test_config)

        # Redirect stdout to capture output
        import sys
        from io import StringIO
        captured_output = StringIO()
        sys.stdout = captured_output

        fbasher.execute_script("F1")

        sys.stdout = sys.__stdout__

        # Subprocess prints directly to sys.stdout, so we can only capture
        # Python's print statements using StringIO. We need an alternative verification.
        self.assertIn("Finished executing F1.", captured_output.getvalue())

if __name__ == '__main__':
    unittest.main()
