"""Unit tests for the utility / helper functions in app.py.

These cover the modules that previously had zero test coverage:
  - generatePassword
  - generate_username
  - generate_birthday
  - getRandomeUserAgent
  - parse_sms_response
  - parse_sms_code
  - load_csv_data
  - module-level constants (SELECTORS, SITE_LIST, config values)
"""

import os
import sys
import csv
import string
import re
from unittest.mock import patch

import pytest

# Ensure the project root is on sys.path so `import app` works.
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

# conftest.py stubs out heavy third-party imports before we reach here.
import app


# ── generatePassword ────────────────────────────────────────────────────────

class TestGeneratePassword:
    def test_length_within_range(self):
        for _ in range(50):
            pwd = app.generatePassword()
            assert 8 <= len(pwd) <= 12

    def test_contains_valid_characters_only(self):
        allowed = set(string.ascii_uppercase + string.ascii_lowercase + string.digits + string.punctuation)
        for _ in range(50):
            pwd = app.generatePassword()
            assert all(ch in allowed for ch in pwd)

    def test_returns_string(self):
        assert isinstance(app.generatePassword(), str)

    def test_randomness(self):
        passwords = {app.generatePassword() for _ in range(20)}
        assert len(passwords) > 1, "Expected distinct passwords across calls"

    @patch("app.random.randint", return_value=8)
    @patch("app.random.choice", side_effect=lambda s: s[0])
    def test_deterministic_with_mocks(self, mock_choice, mock_randint):
        pwd = app.generatePassword()
        assert len(pwd) == 8
        assert all(ch == pwd[0] for ch in pwd)


# ── generate_username ───────────────────────────────────────────────────────

class TestGenerateUsername:
    def test_auto_generated_format(self):
        for _ in range(20):
            uname = app.generate_username("John", "Doe")
            assert uname.startswith("john.doe")
            digits = uname[len("john.doe"):]
            assert digits.isdigit()
            assert 10000 <= int(digits) <= 99999

    def test_manual_username_returned_as_is(self):
        assert app.generate_username("John", "Doe", "custom_user") == "custom_user"

    def test_empty_manual_triggers_auto(self):
        uname = app.generate_username("Alice", "Smith", "")
        assert uname.startswith("alice.smith")

    def test_case_insensitive(self):
        uname = app.generate_username("JOHN", "DOE")
        assert uname.startswith("john.doe")

    def test_randomness(self):
        names = {app.generate_username("A", "B") for _ in range(20)}
        assert len(names) > 1

    @patch("app.random.randint", return_value=12345)
    def test_deterministic_with_mock(self, mock_randint):
        assert app.generate_username("Foo", "Bar") == "foo.bar12345"


# ── generate_birthday ──────────────────────────────────────────────────────

class TestGenerateBirthday:
    def test_format(self):
        for _ in range(50):
            bday = app.generate_birthday()
            parts = bday.split("/")
            assert len(parts) == 3
            month, day, year = int(parts[0]), int(parts[1]), int(parts[2])
            assert 1 <= month <= 12
            assert 1 <= day <= 28
            assert 1980 <= year <= 1999

    def test_returns_string(self):
        assert isinstance(app.generate_birthday(), str)

    @patch("app.random.randint", side_effect=[6, 15, 1990])
    def test_deterministic(self, mock_randint):
        assert app.generate_birthday() == "6/15/1990"


# ── getRandomeUserAgent ────────────────────────────────────────────────────

class TestGetRandomeUserAgent:
    def test_returns_string(self):
        ua = app.getRandomeUserAgent()
        assert isinstance(ua, str)
        assert len(ua) > 0

    def test_looks_like_user_agent(self):
        ua = app.getRandomeUserAgent()
        assert "Mozilla" in ua or "AppleWebKit" in ua or "Chrome" in ua

    def test_returns_from_known_list(self):
        ua = app.getRandomeUserAgent()
        # All entries in the hard-coded list start with "Mozilla/5.0"
        assert ua.startswith("Mozilla/5.0")


# ── parse_sms_response ─────────────────────────────────────────────────────

class TestParseSmsResponse:
    def test_success(self):
        result = app.parse_sms_response("ACCESS_NUMBER:12345:61412345678")
        assert result["status"] == "success"
        assert result["activation_id"] == "12345"
        assert result["number"] == "+61412345678"

    def test_no_balance(self):
        result = app.parse_sms_response("NO_BALANCE")
        assert result == {"status": "no_balance"}

    def test_unknown_error(self):
        result = app.parse_sms_response("SOME_RANDOM_ERROR")
        assert result["status"] == "error"
        assert result["raw"] == "SOME_RANDOM_ERROR"

    def test_empty_string(self):
        result = app.parse_sms_response("")
        assert result["status"] == "error"

    def test_multiple_colons(self):
        result = app.parse_sms_response("ACCESS_NUMBER:999:12345678:extra")
        assert result["status"] == "success"
        assert result["activation_id"] == "999"
        assert result["number"] == "+12345678"


# ── parse_sms_code ─────────────────────────────────────────────────────────

class TestParseSmsCode:
    def test_status_ok(self):
        assert app.parse_sms_code("STATUS_OK:123456") == "123456"

    def test_status_wait(self):
        assert app.parse_sms_code("STATUS_WAIT_CODE") == ""

    def test_empty_input(self):
        assert app.parse_sms_code("") == ""

    def test_unexpected_input(self):
        assert app.parse_sms_code("RANDOM_STUFF") == ""


# ── load_csv_data ──────────────────────────────────────────────────────────

class TestLoadCsvData:
    def test_reads_csv(self, sample_csv):
        data = app.load_csv_data(sample_csv)
        assert data == [["Alice", "Smith"], ["Bob", "Jones"]]

    def test_returns_list_of_lists(self, sample_csv):
        data = app.load_csv_data(sample_csv)
        assert isinstance(data, list)
        for row in data:
            assert isinstance(row, list)

    def test_empty_csv(self, tmp_path):
        p = tmp_path / "empty.csv"
        p.write_text("")
        assert app.load_csv_data(str(p)) == []

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            app.load_csv_data("/nonexistent/path.csv")

    def test_single_column(self, tmp_path):
        p = tmp_path / "single.csv"
        with open(p, "w", newline="") as f:
            csv.writer(f).writerows([["one"], ["two"]])
        assert app.load_csv_data(str(p)) == [["one"], ["two"]]


# ── Module-level constants ─────────────────────────────────────────────────

class TestConstants:
    def test_selectors_keys(self):
        expected_keys = {
            "create_account", "for_my_personal_use", "first_name", "last_name",
            "username", "password", "confirm_password", "next", "phone_number",
            "code", "acc_phone_number", "acc_day", "acc_month", "acc_year",
            "acc_gender", "username_warning", "username_select",
        }
        assert expected_keys == set(app.SELECTORS.keys())

    def test_selectors_values_are_strings_or_lists(self):
        for key, val in app.SELECTORS.items():
            assert isinstance(val, (str, list)), f"SELECTORS[{key!r}] has unexpected type"

    def test_site_list_non_empty(self):
        assert len(app.SITE_LIST) > 0

    def test_site_list_urls(self):
        for url in app.SITE_LIST:
            assert url.startswith("http://") or url.startswith("https://")

    def test_config_values(self):
        assert app.WAIT > 0
        assert app.REQUEST_MAX_TRY > 0
        assert isinstance(app.AUTO_GENERATE_UERINFO, bool)
        assert isinstance(app.AUTO_GENERATE_NUMBER, int)
        assert app.AUTO_GENERATE_NUMBER > 0

    def test_sms_activate_url(self):
        assert "sms-activate.org" in app.sms_activate_url

    def test_phone_request_params_structure(self):
        assert "api_key" in app.phone_request_params
        assert "action" in app.phone_request_params
        assert app.phone_request_params["action"] == "getNumber"
        assert "country" in app.phone_request_params
        assert "service" in app.phone_request_params

    def test_status_param_structure(self):
        assert "api_key" in app.status_param
        assert app.status_param["action"] == "getStatus"
