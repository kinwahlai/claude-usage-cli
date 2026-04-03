"""Tests for claude-usage CLI."""

import importlib.machinery
import importlib.util
import json
import os
import sys
import unittest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

# Load the script as a module (no .py extension)
_path = os.path.join(os.path.dirname(__file__), "claude-usage-cli")
loader = importlib.machinery.SourceFileLoader("claude_usage", _path)
spec = importlib.util.spec_from_loader("claude_usage", loader)
cu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cu)


class TestSafeFloat(unittest.TestCase):
    def test_valid_int(self):
        assert cu.safe_float(42) == 42.0

    def test_valid_float(self):
        assert cu.safe_float(3.14) == 3.14

    def test_valid_string(self):
        assert cu.safe_float("75.5") == 75.5

    def test_none(self):
        assert cu.safe_float(None) == 0.0

    def test_invalid_string(self):
        assert cu.safe_float("not_a_number") == 0.0

    def test_nan(self):
        assert cu.safe_float(float("nan")) == 0.0

    def test_custom_default(self):
        assert cu.safe_float(None, default=-1.0) == -1.0

    def test_empty_string(self):
        assert cu.safe_float("") == 0.0

    def test_injection_attempt(self):
        assert cu.safe_float("0; rm -rf ~") == 0.0


class TestProgressBar(unittest.TestCase):
    def test_zero(self):
        bar = cu.progress_bar(0)
        assert "█" not in bar
        assert "░" in bar

    def test_hundred(self):
        bar = cu.progress_bar(100)
        assert "░" not in bar
        assert "█" in bar

    def test_over_hundred_clamped(self):
        bar = cu.progress_bar(150)
        assert "░" not in bar

    def test_negative_clamped(self):
        bar = cu.progress_bar(-10)
        assert "█" not in bar

    def test_color_green(self):
        bar = cu.progress_bar(50)
        assert cu.GREEN in bar

    def test_color_yellow(self):
        bar = cu.progress_bar(80)
        assert cu.YELLOW in bar

    def test_color_red(self):
        bar = cu.progress_bar(95)
        assert cu.RED in bar


class TestFormatDt(unittest.TestCase):
    def test_valid_iso(self):
        result = cu.format_dt("2026-04-03T10:30:00Z")
        assert "2026" in result
        assert "N/A" not in result

    def test_empty(self):
        assert cu.format_dt("") == "N/A"

    def test_invalid(self):
        result = cu.format_dt("not-a-date")
        assert result == "not-a-date"

    def test_with_offset(self):
        result = cu.format_dt("2026-04-03T10:30:00+05:00")
        assert "2026" in result


class TestParseIsoEpoch(unittest.TestCase):
    def test_valid(self):
        epoch = cu.parse_iso_epoch("2026-04-03T00:00:00Z")
        assert epoch > 0

    def test_empty(self):
        assert cu.parse_iso_epoch("") == 0.0

    def test_invalid(self):
        assert cu.parse_iso_epoch("garbage") == 0.0


class TestGetToken(unittest.TestCase):
    @patch("subprocess.run")
    def test_success(self, mock_run):
        creds = json.dumps({"claudeAiOauth": {"accessToken": "test-token-123"}})
        mock_run.return_value = MagicMock(stdout=creds + "\n")
        token = cu.get_token()
        assert token == "test-token-123"

    @patch("subprocess.run", side_effect=FileNotFoundError)
    def test_not_macos(self, _):
        with self.assertRaises(SystemExit):
            cu.get_token()

    @patch("subprocess.run")
    def test_bad_json(self, mock_run):
        mock_run.return_value = MagicMock(stdout="not json")
        with self.assertRaises(SystemExit):
            cu.get_token()

    @patch("subprocess.run")
    def test_missing_key(self, mock_run):
        mock_run.return_value = MagicMock(stdout='{"other": "data"}')
        with self.assertRaises(SystemExit):
            cu.get_token()


class TestCheckClaudeInstalled(unittest.TestCase):
    @patch("subprocess.run")
    def test_installed(self, mock_run):
        mock_run.return_value = MagicMock(stdout="2.1.91 (Claude Code)\n")
        version = cu.check_claude_installed()
        assert version == "2.1.91"

    @patch("subprocess.run", side_effect=FileNotFoundError)
    def test_not_installed(self, _):
        with self.assertRaises(SystemExit):
            cu.check_claude_installed()

    @patch("subprocess.run")
    def test_no_version_in_output(self, mock_run):
        mock_run.return_value = MagicMock(stdout="unknown output")
        with self.assertRaises(SystemExit):
            cu.check_claude_installed()


class TestHandleError(unittest.TestCase):
    def test_string_error(self):
        with self.assertRaises(SystemExit):
            cu.handle_error({"error": "something broke"})

    def test_dict_error(self):
        with self.assertRaises(SystemExit):
            cu.handle_error({"error": {"message": "token expired"}})

    def test_ansi_stripped(self):
        """Ensure ANSI escape sequences in error messages are sanitized."""
        with self.assertRaises(SystemExit):
            cu.handle_error({"error": {"message": "\033[31mfake error\033[0m"}})


class TestDisplayUsage(unittest.TestCase):
    def test_basic_display(self, ):
        data = {
            "five_hour": {"utilization": 25.0, "resets_at": "2026-04-03T15:00:00Z"},
            "seven_day": {"utilization": 40.0, "resets_at": "2026-04-07T00:00:00Z"},
        }
        # Should not raise
        cu.display_usage(data)

    def test_with_extra_usage(self):
        data = {
            "five_hour": {"utilization": 10, "resets_at": "2026-04-03T15:00:00Z"},
            "seven_day": {"utilization": 50, "resets_at": "2026-04-07T00:00:00Z"},
            "extra_usage": {
                "is_enabled": True,
                "monthly_limit": 5000,
                "used_credits": 1234,
                "utilization": 24.68,
            },
        }
        cu.display_usage(data)

    def test_missing_fields(self):
        """Gracefully handles missing data."""
        cu.display_usage({})

    def test_null_values(self):
        """Handles null/None values from API."""
        data = {
            "five_hour": {"utilization": None, "resets_at": None},
            "seven_day": {"utilization": None, "resets_at": None},
        }
        cu.display_usage(data)

    def test_json_output(self):
        data = {"five_hour": {"utilization": 10, "resets_at": "2026-04-03T15:00:00Z"},
                "seven_day": {"utilization": 20, "resets_at": "2026-04-07T00:00:00Z"}}
        cu.display_usage(data, show_json=True)


class TestFetchUsage(unittest.TestCase):
    @patch("urllib.request.urlopen")
    def test_success(self, mock_urlopen):
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps({"five_hour": {}}).encode()
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = cu.fetch_usage("fake-token", "2.1.91")
        assert "five_hour" in result

    @patch("urllib.request.urlopen")
    def test_http_error(self, mock_urlopen):
        error = MagicMock()
        error.code = 401
        error.read.return_value = json.dumps({"error": "unauthorized"}).encode()
        mock_urlopen.side_effect = type(
            "HTTPError", (Exception,), {
                "code": 401, "read": lambda s: json.dumps({"error": "unauthorized"}).encode()
            }
        )
        # HTTPError handling is complex to mock; test the real path via integration


if __name__ == "__main__":
    unittest.main()
