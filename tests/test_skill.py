import io
import os
import shutil
import subprocess
import sys
import time
import unittest
from contextlib import redirect_stdout
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from urllib.parse import urlsplit
from zipfile import ZipFile

from playwright.sync_api import sync_playwright
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

SKILL = Path(__file__).resolve().parents[1] / "skills" / "ilb-saberes-course-solver"
sys.path.insert(0, str(SKILL / "scripts"))

import course_automator
from browser_session import course_page
from pdf_collector import collect_course_pdf, extract_pdf_text
from quiz_engine import QuizEngine
from survey_engine import advance_survey, start_survey


def fixture_pdf():
    writer = PdfWriter()
    page = writer.add_blank_page(width=240, height=120)
    font = DictionaryObject({
        NameObject("/Type"): NameObject("/Font"),
        NameObject("/Subtype"): NameObject("/Type1"),
        NameObject("/BaseFont"): NameObject("/Helvetica"),
    })
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font}),
    })
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 12 60 Td (Material de teste do ILB) Tj ET")
    page.replace_contents(stream)
    output = io.BytesIO()
    writer.write(output)
    return output.getvalue()


PDF = fixture_pdf()


class MoodleFixture(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path == "/course/view.php":
            links = {
                "id=1": '<a href="../mod/resource/view.php?id=10">Apostila Acessível</a>',
                "id=2": '<a href="../mod/folder/view.php?id=20">Conteúdo do curso em PDF</a>',
            }
            self.respond(
                links.get(url.query, "Sem apostila") + '<a href="/mod/quiz/view.php">Exercícios de Fixação</a>',
                headers={"Set-Cookie": "session=fixture; Max-Age=3600; Path=/; HttpOnly"},
            )
        elif url.path == "/mod/resource/view.php":
            self.respond("", status=302, headers={"Location": "/pluginfile.php/apostila.pdf"})
        elif url.path in {"/pluginfile.php/apostila.pdf", "/folder.zip"}:
            if "session=fixture" not in self.headers.get("Cookie", ""):
                self.respond("Sessão necessária", status=403)
            elif url.path.endswith(".pdf"):
                self.respond(PDF, content_type="application/pdf")
            else:
                archive = io.BytesIO()
                with ZipFile(archive, "w") as output:
                    output.writestr("subpasta/apostila.pdf", PDF)
                self.respond(archive.getvalue(), "application/zip", headers={
                    "Content-Disposition": 'attachment; filename="conteudo.zip"',
                })
        elif url.path == "/mod/folder/view.php":
            self.respond('<form action="/folder.zip"><button>Download da pasta</button></form>')
        elif url.path == "/mod/quiz/view.php":
            self.respond('<a href="/mod/quiz/attempt.php?page=1">Tentar responder o questionário agora</a>')
        elif url.path == "/mod/quiz/attempt.php" and url.query == "page=single":
            self.respond('''<div class="que"><div class="qtext">Associe a letra à posição.</div>
                <table class="answer"><tr><td>A</td><td><select><option value="0">Escolha...</option>
                <option value="1">Primeira</option></select></td></tr></table></div>
                <a href="/mod/quiz/summary.php">Finish attempt</a>''')
        elif url.path == "/mod/quiz/attempt.php" and url.query == "page=1":
            self.respond('''<form id="responseform" action="/mod/quiz/attempt.php">
                <div class="que"><span class="qtext">Qual letra vem primeiro?</span>
                <div class="answer"><label><input name="q" type="radio"> A</label>
                <label><input name="q" type="radio"> B</label></div></div>
                <input type="hidden" name="page" value="2"><input type="hidden" name="nextpage" value="1">
                <button name="next">Prosseguir</button></form>''')
        elif url.path == "/mod/quiz/attempt.php":
            self.respond('''<a href="/mod/quiz/summary.php?incomplete">Finalizar tentativa</a>
                <form id="responseform" action="/mod/quiz/summary.php">
                <div class="que"><div class="qtext">Selecione as letras.</div>
                <div class="answer"><label><input type="checkbox"> A</label>
                <label><input type="checkbox"> B</label></div></div>
                <div class="que"><div class="qtext">Explique o resultado.</div>
                <label for="reason">Justificativa</label><textarea id="reason"></textarea></div>
                <div class="que"><div class="qtext">Informe a distância.</div>
                <label>Distância <input type="number"></label>
                <label>Unidade <select><option value="">Escolha</option><option value="m">Metros</option></select></label>
                <input type="hidden" value="internal"><input value="Indisponível" disabled></div>
                <div class="que description"><div class="qtext">Informação complementar.</div></div>
                <input type="hidden" name="nextpage" value="-1"><button name="next">Conferir</button></form>''')
        elif url.path == "/mod/quiz/summary.php":
            status = "Ainda não respondida" if url.query == "incomplete" else "Resposta salva"
            self.respond(f'''<table class="quizsummaryofattempt"><tr><td>{status}</td></tr></table>
                <button onclick="document.querySelector('.modal-content').hidden=false">Enviar tudo e terminar</button>
                <div class="modal-content" hidden><a href="/mod/quiz/review.php">Enviar tudo e terminar</a></div>''')
        elif url.path == "/mod/quiz/review.php":
            self.respond('<table class="quizreviewsummary"><tr><td>Nota 10</td></tr></table>')
        elif url.path == "/survey":
            pages = {
                "": '<a href="/survey?step=1">Responda às perguntas</a>',
                "step=1": '<a href="/survey?step=2">Próxima página</a>',
                "step=2": '<a href="/survey?done">Enviar enquete</a>',
                "done": "Formulário confirmado",
            }
            self.respond(f'<main id="region-main">{pages[url.query]}</main>')
        else:
            self.respond("Página não encontrada", status=404)

    def respond(self, body, content_type="text/html; charset=utf-8", status=200, headers=None):
        data = body.encode("utf-8") if isinstance(body, str) else body
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *_):
        pass


class SkillTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), MoodleFixture)
        cls.addClassCleanup(cls.server.server_close)
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.addClassCleanup(cls.server.shutdown)
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    def test_python_installer_copies_the_whole_skill(self):
        with TemporaryDirectory() as directory:
            source_skill = Path(directory) / "extracted" / SKILL.name
            shutil.copytree(SKILL, source_skill)
            private_material = source_skill / "curso_material"
            private_material.mkdir()
            (private_material / "conteudo_completo.txt").write_text("Exemplo local", encoding="utf-8")
            target = Path(directory) / ".agents" / "skills"
            subprocess.run([sys.executable, source_skill / "scripts/install_skill.py", "--target", target], check=True)
            installed = target / SKILL.name
            self.assertFalse((installed / private_material.name).exists())
            for source in SKILL.rglob("*"):
                if source.is_file() and source.suffix != ".pyc":
                    self.assertEqual(source.read_bytes(), (installed / source.relative_to(SKILL)).read_bytes())

    def test_browser_engines_download_and_reuse_profile(self):
        browsers = os.environ.get("SABERES_TEST_BROWSERS", "chromium,firefox,webkit").split(",")
        with sync_playwright() as playwright, TemporaryDirectory() as directory:
            for browser in browsers:
                with self.subTest(browser=browser):
                    profile = Path(directory) / browser
                    options = {"browser": browser, "profile": profile, "headless": True}
                    with course_page(playwright, self.base + "/course/view.php?id=1", **options) as page:
                        output = Path(directory) / "direct"
                        self.assertIn("Material de teste do ILB", extract_pdf_text(collect_course_pdf(page, output)))
                    with course_page(playwright, self.base + "/course/view.php?id=2", **options) as page:
                        output = Path(directory) / "folder"
                        self.assertIn("Material de teste do ILB", extract_pdf_text(collect_course_pdf(page, output)))
                    with course_page(playwright, self.base + "/survey", **options) as page:
                        self.assertIn("fixture", [cookie["value"] for cookie in page.context.cookies()])

    def test_cli_writes_material_and_reports_missing_pdf(self):
        with TemporaryDirectory() as directory:
            output = Path(directory) / "material"
            options = ["--headless", "--profile", str(Path(directory) / "profile"), "--output", str(output)]
            with patch.object(course_automator, "COURSE_URL", self.base + "/course/view.php?id={course_id}"):
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(course_automator.main(["--course-id", "1", *options]), 0)
                    self.assertIn("Exercícios de Fixação", stdout.getvalue())
                self.assertIn("PÁGINA 1", (output / "conteudo_completo.txt").read_text(encoding="utf-8"))
                self.assertEqual(course_automator.main(["--course-id", "3", *options]), 1)

    def test_cdp_reuses_course_tab_and_keeps_browser_running(self):
        with TemporaryDirectory() as directory, sync_playwright() as playwright:
            profile = Path(directory)
            cdp_file = profile / "DevToolsActivePort"
            command = [playwright.chromium.executable_path, "--headless=new", "--no-sandbox", "--no-first-run",
                       "--remote-debugging-port=0", f"--user-data-dir={profile}", "about:blank"]
            process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                deadline = time.monotonic() + 15
                while not cdp_file.is_file() and process.poll() is None and time.monotonic() < deadline:
                    time.sleep(0.05)
                port = cdp_file.read_text(encoding="utf-8").splitlines()[0]
                url = self.base + "/course/view.php?id=1"
                options = {"cdp_url": f"http://127.0.0.1:{port}"}
                with course_page(playwright, url, **options) as page:
                    tab_count = len(page.context.pages)
                with course_page(playwright, url, **options) as page:
                    self.assertEqual(len(page.context.pages), tab_count)
                    self.assertEqual(page.url, url)
                    self.assertIsNone(process.poll())
                    session = page.context.browser.new_browser_cdp_session()
                    session.send("Browser.close")
                process.wait(timeout=10)
            finally:
                if process.poll() is None:
                    process.terminate()
                process.wait(timeout=10)

    def test_quiz_pagination_and_survey(self):
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(5000)
            page.goto(self.base + "/mod/quiz/view.php")
            engine = QuizEngine(page)
            engine.start_or_continue_attempt()
            question, = engine.extract_page_questions()
            self.assertEqual(question["options"], ["A", "B"])
            self.assertIsNone(question["number"])
            engine.answer_radio(question["element"], "A")
            with self.assertRaisesRegex(RuntimeError, "páginas seguintes"):
                engine.finalize_and_submit()
            self.assertTrue(engine.next_page())
            questions = engine.extract_page_questions()
            self.assertEqual([question["type"] for question in questions], ["checkbox", "textarea", "mixed", "description"])
            engine.answer_checkboxes(questions[0]["element"], ["A", "B"])
            text_field, = questions[1]["fields"]
            self.assertEqual(text_field["label"], "Justificativa")
            text_field["element"].fill("Resultado fundamentado")
            number_field, unit_field = questions[2]["fields"]
            self.assertEqual(number_field["type"], "number")
            self.assertEqual(unit_field["options"], ["Metros"])
            number_field["element"].fill("10")
            unit_field["element"].select_option(label="Metros")
            self.assertEqual(questions[3]["fields"], [])
            self.assertFalse(engine.next_page())
            self.assertIn("Nota 10", engine.finalize_and_submit())
            page.goto(self.base + "/mod/quiz/attempt.php?page=single")
            question, = engine.extract_page_questions()
            self.assertEqual(question["type"], "matching")
            self.assertEqual(question["options"], [{"prompt": "A", "options": ["Primeira"]}])
            engine.answer_matching(question["element"], {"A": "Primeira"})
            self.assertFalse(engine.next_page())
            self.assertIn("Nota 10", engine.finalize_and_submit())
            page.goto(self.base + "/mod/quiz/summary.php?incomplete")
            with self.assertRaisesRegex(RuntimeError, "resumo"):
                engine.finalize_and_submit()
            page.goto(self.base + "/mod/quiz/attempt.php?page=single")
            page.set_content('''<div class="que" id="old"><div class="qtext">Primeira página</div></div>
                <button onclick="document.getElementById('old').outerHTML =
                '&lt;div class=que id=new&gt;&lt;div class=qtext&gt;Outra página&lt;/div&gt;&lt;/div&gt;'">
                Próxima página</button>''')
            same_url = page.url
            self.assertTrue(engine.next_page())
            self.assertEqual(page.url, same_url)
            question, = engine.extract_page_questions()
            self.assertEqual(question["text"], "Outra página")
            page.goto(self.base + "/survey")
            start_survey(page)
            self.assertEqual(advance_survey(page), "next")
            self.assertEqual(advance_survey(page), "submitted")
            self.assertIn("Formulário confirmado", page.locator("main").inner_text())
            browser.close()
