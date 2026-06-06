import sys
import os
import csv
import types
import tempfile

import pytest

# ---------------------------------------------------------------------------
# Stub out heavy third-party imports so we can import app.py without needing
# selenium, seleniumwire, webdriver-manager, fake-useragent, or free-proxy
# installed in the test environment.
# ---------------------------------------------------------------------------


def _make_stub_module(name):
    mod = types.ModuleType(name)
    sys.modules[name] = mod
    return mod


# seleniumwire & selenium stubs
for _mod_name in [
    "seleniumwire",
    "seleniumwire.webdriver",
    "selenium",
    "selenium.webdriver",
    "selenium.webdriver.support",
    "selenium.webdriver.support.expected_conditions",
    "selenium.webdriver.chrome",
    "selenium.webdriver.chrome.service",
    "selenium.webdriver.chrome.options",
    "selenium.webdriver.firefox",
    "selenium.webdriver.firefox.options",
    "selenium.webdriver.support.ui",
    "selenium.webdriver.common",
    "selenium.webdriver.common.by",
    "selenium.webdriver.common.proxy",
    "selenium.common",
    "selenium.common.exceptions",
    "webdriver_manager",
    "webdriver_manager.chrome",
    "webdriver_manager.firefox",
    "fp",
    "fp.fp",
    "fake_useragent",
]:
    _make_stub_module(_mod_name)

# Provide the names that app.py imports from these modules
sys.modules["seleniumwire.webdriver"].webdriver = type("webdriver", (), {"Chrome": None, "Firefox": None})()
sys.modules["selenium.webdriver.chrome.service"].Service = object
sys.modules["selenium.webdriver.chrome.options"].Options = type("Options", (), {})
sys.modules["selenium.webdriver.firefox.options"].Options = type("Options", (), {})
sys.modules["selenium.webdriver.support.ui"].WebDriverWait = object
sys.modules["selenium.webdriver.support.ui"].Select = object
sys.modules["selenium.webdriver.common.by"].By = type("By", (), {"XPATH": "xpath"})
sys.modules["selenium.webdriver.common.proxy"].Proxy = object
sys.modules["selenium.webdriver.common.proxy"].ProxyType = object
sys.modules["webdriver_manager.chrome"].ChromeDriverManager = object
sys.modules["webdriver_manager.firefox"].GeckoDriverManager = object
sys.modules["fp.fp"].FreeProxy = object
sys.modules["fake_useragent"].UserAgent = lambda **kw: type("UA", (), {"random": "FakeAgent/1.0"})()

# Provide expected_conditions alias used via "import ... as EC"
sys.modules["selenium.webdriver.support.expected_conditions"] = types.ModuleType(
    "selenium.webdriver.support.expected_conditions"
)

# Provide wildcard import from selenium.common.exceptions (nothing needed)
sys.modules["selenium.common.exceptions"].__all__ = []

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_csv(tmp_path):
    """Create a small CSV file and return its path."""
    p = tmp_path / "sample.csv"
    with open(p, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Alice", "Smith"])
        writer.writerow(["Bob", "Jones"])
    return str(p)
