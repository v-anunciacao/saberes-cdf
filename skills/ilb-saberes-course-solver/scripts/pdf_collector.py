"""Coleta a apostila do Módulo de Apoio e extrai seu texto por página."""

import re
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urljoin, urlsplit
from zipfile import ZipFile, is_zipfile

from playwright.sync_api import Page
from pypdf import PdfReader

SUPPORT_LINK = re.compile(r"conteúdo do curso em pdf|apostila", re.IGNORECASE)
FOLDER_DOWNLOAD = re.compile(r"download da pasta", re.IGNORECASE)


def fetch_material(page: Page, url: str) -> bytes:
    course = urlsplit(page.url)
    for _ in range(6):
        target = urlsplit(url)
        if (target.scheme, target.netloc) != (course.scheme, course.netloc):
            raise RuntimeError("O link do material aponta para outro domínio. Verifique-o na interface do curso.")
        response = page.request.get(url, max_redirects=0)
        try:
            if 300 <= response.status < 400 and (location := response.headers.get("location")):
                url = urljoin(url, location)
                continue
            if not response.ok:
                raise RuntimeError(f"O Moodle retornou HTTP {response.status} ao baixar o material.")
            return response.body()
        finally:
            response.dispose()
    raise RuntimeError("O link do material excedeu o limite de redirecionamentos.")


def as_pdf(data: bytes) -> bytes | None:
    if data.startswith(b"%PDF-"):
        return data
    archive_data = BytesIO(data)
    if not is_zipfile(archive_data):
        return data if b"%PDF-" in data[:1024] else None
    with ZipFile(archive_data) as archive:
        for entry in archive.infolist():
            if not entry.is_dir() and entry.filename.lower().endswith(".pdf"):
                with archive.open(entry) as candidate:
                    content = candidate.read(1024)
                    if b"%PDF-" in content:
                        return content + candidate.read()
    return None


def find_material(page: Page) -> bytes:
    support = page.get_by_role("link", name=SUPPORT_LINK).first
    if support.count():
        href = support.get_attribute("href")
        if href:
            url = urljoin(page.url, href)
            path = urlsplit(url).path.lower()
            if not path.endswith("/mod/folder/view.php"):
                pdf = as_pdf(fetch_material(page, url))
                if pdf is not None:
                    return pdf
            if urlsplit(page.url).netloc == urlsplit(url).netloc and urlsplit(page.url).scheme == urlsplit(url).scheme:
                page.goto(url, wait_until="domcontentloaded")

    links = page.locator("a[href*='.pdf' i], iframe[src*='.pdf' i], embed[src*='.pdf' i], object[data*='.pdf' i]")
    for link in links.all():
        href = link.get_attribute("href") or link.get_attribute("src") or link.get_attribute("data")
        if href:
            pdf = as_pdf(fetch_material(page, urljoin(page.url, href)))
            if pdf is not None:
                return pdf

    download_button = page.get_by_role("button", name=FOLDER_DOWNLOAD).first
    if download_button.count():
        with page.expect_download() as pending:
            download_button.click()
        pdf = as_pdf(pending.value.path().read_bytes())
        if pdf is not None:
            return pdf
    raise RuntimeError("Nenhum PDF encontrado. Confira o Módulo de Apoio e a matrícula no curso.")


def write_material(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    staging = None
    try:
        with NamedTemporaryFile(dir=target.parent, delete=False) as temporary:
            staging = Path(temporary.name)
            temporary.write(data)
        staging.replace(target)
    finally:
        if staging is not None:
            staging.unlink(missing_ok=True)


def collect_course_pdf(page: Page, download_dir: str | Path = ".") -> str:
    target = Path(download_dir) / "conteudo_curso.pdf"
    write_material(target, find_material(page))
    return str(target)


def extract_pdf_text(pdf_path: str | Path, output_txt_path: str | Path | None = None) -> str:
    reader = PdfReader(pdf_path)
    pages = [(page.extract_text() or "").strip() for page in reader.pages]
    if not any(pages):
        raise RuntimeError("O PDF não tem texto extraível. Use OCR ou consulte a apostila no navegador.")
    text = "\n\n".join(f"--- PÁGINA {index} ---\n{content}" for index, content in enumerate(pages, 1))
    if output_txt_path is not None:
        write_material(Path(output_txt_path), text.encode("utf-8"))
    return text
