"""Abra um curso do Saberes, liste as atividades e extraia o material em PDF."""

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from zipfile import BadZipFile

from playwright.sync_api import Error, Page, TimeoutError, sync_playwright
from pypdf.errors import PdfReadError

from browser_session import course_page, same_course, validate_cdp_url
from pdf_collector import collect_course_pdf, extract_pdf_text
from runtime_config import BROWSERS

COURSE_URL = "https://saberes.senado.leg.br/course/view.php?id={course_id}"


def require_course(page: Page, url: str, login_timeout: int) -> None:
    form = page.locator("form#login")
    if same_course(page.url, url) and not form.is_visible():
        return
    login = urlsplit(page.url).path.startswith("/login") or form.is_visible()
    if login and login_timeout:
        print("Entre no Saberes na janela do navegador e volte à página do curso.", flush=True)
        try:
            page.wait_for_url(lambda current: same_course(current, url), timeout=login_timeout * 1000)
            form.wait_for(state="hidden", timeout=login_timeout * 1000)
        except TimeoutError as error:
            raise RuntimeError("O curso não abriu após o login. Confira a sessão, a matrícula e o ID do curso.") from error
        return
    raise RuntimeError("O curso não abriu. Confira o ID, a matrícula e o login no perfil do navegador.")


def list_activities(page: Page) -> list[tuple[str, str]]:
    links = page.locator(
        "a[href*='/mod/quiz/view.php'], a[href*='/mod/questionnaire/view.php'], "
        "a[href*='/mod/feedback/view.php'], a[href*='/mod/certificate/view.php'], "
        "a[href*='/mod/customcert/view.php']"
    )
    activities = {}
    for link in links.all():
        url = urljoin(page.url, link.get_attribute("href") or "")
        if urlsplit(url).netloc == urlsplit(page.url).netloc:
            if title := " ".join(link.inner_text().split()):
                activities.setdefault(url, title)
    return [(title, url) for url, title in activities.items()]


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if len(argv) == 2 and all(re.fullmatch(r"[0-9]+", value) for value in argv):
        port, course_id = argv
        argv = ["--cdp-url", f"http://127.0.0.1:{port}", "--course-id", course_id]

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--course-id", required=True, help="ID numérico do curso no Saberes.")
    browsers = parser.add_mutually_exclusive_group()
    browsers.add_argument("--browser", choices=BROWSERS, help="Motor ou canal gerenciado (padrão: chromium).")
    browsers.add_argument("--cdp-url", help="Endpoint CDP local de um navegador Chromium em execução.")
    parser.add_argument("--profile", type=Path, help="Pasta dedicada ao perfil gerenciado do curso.")
    parser.add_argument("--executable", type=Path, help="Executável alternativo da família Chromium.")
    parser.add_argument("--headless", action="store_true", help="Use um perfil gerenciado já autenticado sem janela.")
    parser.add_argument("--login-timeout", type=int, default=180, help="Segundos para entrar no navegador (padrão: 180).")
    parser.add_argument("--output", type=Path, help="Pasta de saída (padrão: curso_material/ID).")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[1-9][0-9]*", args.course_id):
        parser.error("--course-id deve ser um inteiro positivo")
    if args.login_timeout < 0:
        parser.error("--login-timeout deve ser zero ou positivo")
    if args.cdp_url and (args.profile or args.executable or args.headless):
        parser.error("--profile, --executable e --headless se aplicam a navegadores gerenciados")
    if args.executable and args.browser not in {None, "chromium"}:
        parser.error("use --browser chromium com --executable")
    if args.cdp_url:
        try:
            validate_cdp_url(args.cdp_url)
        except ValueError as error:
            parser.error(str(error))

    url = COURSE_URL.format(course_id=args.course_id)
    output = args.output or Path("curso_material") / args.course_id
    try:
        with sync_playwright() as playwright:
            with course_page(
                playwright, url, browser=args.browser or "chromium", profile=args.profile,
                executable=args.executable, cdp_url=args.cdp_url, headless=args.headless,
            ) as page:
                require_course(page, url, login_timeout=0 if args.headless else args.login_timeout)
                activities = list_activities(page)
                pdf_path = collect_course_pdf(page, output)
                text_path = output / "conteudo_completo.txt"
                text_path.unlink(missing_ok=True)
                extract_pdf_text(pdf_path, text_path)
        print(f"PDF: {Path(pdf_path).resolve()}")
        print(f"Texto por página: {text_path.resolve()}")
        if activities:
            print("Atividades visíveis no curso:")
            for title, activity_url in activities:
                print(f"- {title} — {activity_url}")
    except (Error, OSError, RuntimeError, ValueError, PdfReadError, BadZipFile) as error:
        print(f"Falha: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
