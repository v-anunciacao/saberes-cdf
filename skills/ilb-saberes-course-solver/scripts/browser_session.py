"""Sessões Playwright gerenciadas e conexão a Chromium por CDP local."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import Playwright

from runtime_config import BROWSERS, CHROMIUM_CHANNELS, RUNTIME_DIR


def validate_cdp_url(url: str) -> str:
    endpoint = urlsplit(url)
    if (
        endpoint.scheme not in {"http", "ws"}
        or endpoint.hostname not in {"localhost", "127.0.0.1", "::1"}
        or endpoint.username is not None
        or endpoint.port is None
        or endpoint.port < 1
    ):
        raise ValueError("Use um endpoint CDP local com porta, como http://127.0.0.1:7622.")
    return url


def same_course(current: str, requested: str) -> bool:
    current_url, target_url = urlsplit(current), urlsplit(requested)
    return (
        (current_url.scheme, current_url.netloc, current_url.path)
        == (target_url.scheme, target_url.netloc, target_url.path)
        and parse_qs(current_url.query).get("id") == parse_qs(target_url.query).get("id")
    )


@contextmanager
def course_page(
    playwright: Playwright,
    url: str,
    *,
    browser: str = "chromium",
    profile: Path | None = None,
    executable: Path | None = None,
    cdp_url: str | None = None,
    headless: bool = False,
):
    if browser not in BROWSERS:
        raise ValueError(f"Navegador desconhecido: {browser}")
    if cdp_url:
        connection = playwright.chromium.connect_over_cdp(validate_cdp_url(cdp_url), timeout=10_000)
        contexts = connection.contexts
        if not contexts:
            raise RuntimeError("A sessão CDP não oferece um contexto de navegação.")
        for context in contexts:
            for page in context.pages:
                if same_course(page.url, url):
                    yield page
                    return
        page = contexts[0].new_page()
        page.goto(url, wait_until="domcontentloaded")
        yield page
        return

    options = {"headless": headless, "accept_downloads": True}
    engine = browser
    profile_name = browser
    if browser in CHROMIUM_CHANNELS:
        engine = "chromium"
        options["channel"] = browser
    if executable:
        if browser != "chromium":
            raise ValueError("Use --browser chromium com --executable.")
        executable = executable.expanduser().resolve(strict=True)
        options["executable_path"] = executable
        path_hash = sha256(str(executable).encode()).hexdigest()[:10]
        profile_name = f"{executable.stem}-{path_hash}"

    user_data_dir = profile or RUNTIME_DIR / "profiles" / profile_name
    context = getattr(playwright, engine).launch_persistent_context(user_data_dir.expanduser(), **options)
    try:
        page = context.pages[0] if context.pages else context.new_page()
        page.goto(url, wait_until="domcontentloaded")
        yield page
    finally:
        context.close()
