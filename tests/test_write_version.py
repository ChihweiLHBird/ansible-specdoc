"""Tests for scripts/write_version.py"""

import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
    "scripts",
    "write_version.py",
)


class TestWriteVersion(unittest.TestCase):
    """The release version is treated as data, never as code"""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()  # pylint: disable=R1732
        self.output = os.path.join(self._tmp.name, "version.py")

    def tearDown(self):
        self._tmp.cleanup()

    def run_script(self, version):
        """Runs the script with SPECDOC_VERSION set to version (None unsets it)"""
        env = dict(os.environ)
        env.pop("SPECDOC_VERSION", None)
        if version is not None:
            env["SPECDOC_VERSION"] = version

        return subprocess.run(
            [sys.executable, SCRIPT, self.output],
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )

    def written_version(self):
        """Returns the version the generated file defines"""
        namespace = {}
        with open(self.output, "r") as file:
            exec(file.read(), namespace)  # pylint: disable=exec-used
        return namespace["__version__"]

    def test_unset_defaults_to_0_0_0(self):
        """A local build without SPECDOC_VERSION gets 0.0.0"""
        result = self.run_script(None)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.written_version(), "0.0.0")

    def test_release_tag(self):
        """A release tag loses its leading v"""
        result = self.run_script("v1.2.3")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.written_version(), "1.2.3")
        with open(self.output, "r") as file:
            self.assertEqual(
                file.read(),
                '"""The version of this ansible-specdoc package."""\n\n'
                '__version__ = "1.2.3"\n',
            )

    def test_empty_value_stops_the_build(self):
        """A manual workflow run has no tag, so the value is empty"""
        result = self.run_script("")

        self.assertEqual(result.returncode, 1)
        self.assertIn("set but empty", result.stderr)
        self.assertFalse(os.path.exists(self.output))

    def test_tag_text_is_never_run(self):
        """Quotes and shell syntax in a tag are rejected, not executed"""
        marker = os.path.join(self._tmp.name, "ran")

        for tag in (f"v1.0.0';touch {marker};'", 'v1"2', "v1$(id)"):
            with self.subTest(tag=tag):
                result = self.run_script(tag)

                self.assertEqual(result.returncode, 1)
                self.assertIn("not a valid PEP 440 version", result.stderr)
                self.assertFalse(os.path.exists(self.output))
                self.assertFalse(os.path.exists(marker))
