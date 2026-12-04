"""Operações de interface para tentativas de questionário do Moodle."""

import re
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page

START = re.compile(r"continuar a tentativa|tentar responder|fazer uma (nova|outra) tentativa", re.IGNORECASE)
CONFIRM_START = re.compile(r"^iniciar tentativa$", re.IGNORECASE)
NEXT = re.compile(r"próxima página|página seguinte", re.IGNORECASE)
FINISH = re.compile(r"^finalizar tentativa", re.IGNORECASE)
SUBMIT = re.compile(r"^enviar tudo e terminar$", re.IGNORECASE)
UNANSWERED = re.compile(r"não respondid[ao]|ainda não respondid[ao]|resposta não salva|resposta incompleta", re.IGNORECASE)
VISIBLE_MODAL = ".modal-content:visible, .moodle-dialogue:visible"


def action(container: Page | Locator, name: re.Pattern) -> Locator:
    button = container.get_by_role("button", name=name)
    link = container.get_by_role("link", name=name)
    return button.or_(link).filter(visible=True).first


def label_for(control: Locator) -> str:
    return control.evaluate("element => Array.from(element.labels || [], label => label.innerText.trim()).join(' ')")


class QuizEngine:
    def __init__(self, page: Page):
        self.page = page

    def start_or_continue_attempt(self) -> None:
        if self.page.locator(".que").count():
            return
        action(self.page, START).click()
        confirm = action(self.page.locator(VISIBLE_MODAL), CONFIRM_START)
        questions = self.page.locator(".que:visible").first
        confirm.or_(questions).first.wait_for()
        if confirm.is_visible():
            confirm.click()
        questions.wait_for()

    def extract_page_questions(self) -> list[dict]:
        extracted = []
        for index, question in enumerate(self.page.locator(".que").all()):
            number = question.locator(".info .no").first
            text = question.locator(".qtext").first
            controls = question.locator(".answer input[type='radio'], .answer input[type='checkbox']").all()
            rows = question.locator(".answer tr").filter(has=self.page.locator("select")).all()
            kind = "unknown"
            options = []
            if rows:
                kind = "matching"
                options = [
                    {"prompt": row.locator("td").first.inner_text().strip(),
                     "options": row.locator("select option:not([value=''])").all_inner_texts()}
                    for row in rows
                ]
            elif controls:
                kind = controls[0].get_attribute("type")
                options = [label_for(control) for control in controls]
            extracted.append({
                "index": index,
                "number": number.inner_text() if number.count() else str(index + 1),
                "id": question.get_attribute("id"),
                "text": text.inner_text() if text.count() else question.inner_text(),
                "type": kind,
                "options": options,
                "element": question,
            })
        return extracted

    def answer_radio(self, question: Locator, label: str) -> None:
        question.get_by_role("radio", name=label, exact=True).check()

    def answer_checkboxes(self, question: Locator, labels: list[str]) -> None:
        controls = question.locator(".answer input[type='checkbox']").all()
        resolved = {label_for(control): control for control in controls}
        if len(resolved) != len(controls) or not set(labels) <= resolved.keys() or not all(resolved):
            raise ValueError("Confira os rótulos das alternativas antes de marcar as respostas.")
        for label, control in resolved.items():
            control.set_checked(label in labels)

    def answer_matching(self, question: Locator, mapping: dict[str, str]) -> None:
        rows = question.locator(".answer tr").filter(has=self.page.locator("select")).all()
        resolved = {row.locator("td").first.inner_text().strip(): row.locator("select") for row in rows}
        if len(resolved) != len(rows) or not mapping.keys() <= resolved.keys():
            raise ValueError("Confira os enunciados das linhas de associação.")
        for prompt, label in mapping.items():
            resolved[prompt].select_option(label=label)

    def next_page(self) -> bool:
        next_button = action(self.page, NEXT)
        if not next_button.is_visible():
            return False
        current = self.page.url
        next_button.click()
        self.page.wait_for_url(lambda url: url != current, wait_until="domcontentloaded")
        return True

    def finalize_and_submit(self) -> str:
        if action(self.page, NEXT).is_visible():
            raise RuntimeError("A tentativa ainda tem páginas seguintes.")
        if not urlsplit(self.page.url).path.endswith("/summary.php"):
            action(self.page, FINISH).click()
            self.page.wait_for_url("**/summary.php*", wait_until="domcontentloaded")

        summary = self.page.locator("table.quizsummaryofattempt")
        if not summary.count() or UNANSWERED.search(summary.inner_text()):
            raise RuntimeError("Verifique todas as respostas no resumo antes de enviar.")
        action(self.page, SUBMIT).click()
        action(self.page.locator(VISIBLE_MODAL), SUBMIT).click()
        self.page.wait_for_url("**/review.php*", wait_until="domcontentloaded")
        table = self.page.locator("table.quizreviewsummary").first
        return table.inner_text() if table.count() else ""
