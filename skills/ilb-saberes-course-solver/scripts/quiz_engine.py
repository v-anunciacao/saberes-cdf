"""Operações de interface para tentativas de questionário do Moodle."""

import re
from urllib.parse import urlsplit

from playwright.sync_api import Locator, Page

START = re.compile(
    r"continuar a tentativa|tentar responder|fazer uma (nova|outra) tentativa|continue.*attempt|attempt quiz|re-attempt quiz",
    re.IGNORECASE,
)
CONFIRM_START = re.compile(r"^(iniciar tentativa|start attempt)$", re.IGNORECASE)
NEXT = re.compile(r"^(próxima página|página seguinte|next page)", re.IGNORECASE)
FINISH = re.compile(r"^(finalizar tentativa|finish attempt)", re.IGNORECASE)
SUBMIT = re.compile(r"^(enviar tudo e terminar|submit all and finish)$", re.IGNORECASE)
UNANSWERED = re.compile(
    r"não respondid[ao]|sem resposta|resposta não salva|resposta incompleta|not yet answered|not answered|incomplete answer",
    re.IGNORECASE,
)
VISIBLE_MODAL = ".modal-content:visible, .moodle-dialogue:visible"
RESPONSE_CONTROLS = (
    "input:not([type='hidden'], [type='button'], [type='submit'], [type='reset'], [type='image']), "
    "textarea, select, [contenteditable='true'], [contenteditable='plaintext-only'], iframe.tox-edit-area__iframe"
)
PAGE_QUESTIONS = """Array.from(document.querySelectorAll('.que'))
    .filter(question => question.getClientRects().length)
    .map(question => question.id || question.querySelector('.qtext')?.textContent || question.textContent)"""


def action(container: Page | Locator, name: re.Pattern) -> Locator:
    button = container.get_by_role("button", name=name)
    link = container.get_by_role("link", name=name)
    return button.or_(link).filter(visible=True).first


def label_for(control: Locator) -> str:
    return control.evaluate("""element => {
        const labels = Array.from(element.labels || [], label => label.innerText.trim()).join(' ');
        return element.getAttribute('aria-label') || labels;
    }""")


def describe_field(control: Locator) -> dict:
    kind, name, options = control.evaluate(r"""element => {
        const tag = element.localName;
        let kind = tag;
        if (tag === 'input') kind = element.type;
        if (element.isContentEditable || tag === 'iframe') kind = 'editor';
        const placeholder = /^(escolha|selecione|choose|select)\s*[.…]*$/i;
        const options = Array.from(element.querySelectorAll('option:not(:disabled)'))
            .filter(option => option.value !== '' &&
                !(option.index === 0 && option.value === '0' && placeholder.test(option.label.trim())))
            .map(option => option.label);
        return [kind, element.getAttribute('name'), options];
    }""")
    return {"type": kind, "name": name, "label": label_for(control), "options": options, "element": control}


def matching_rows(question: Locator) -> Locator:
    return question.locator(".answer tr:has(> td select)")


def formulation(question: Locator) -> Locator:
    container = question.locator(".formulation").first
    return container if container.count() else question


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
        for index, question in enumerate(self.page.locator(".que:visible").all()):
            number = question.locator(".info .no").first
            text = question.locator(".qtext").first
            controls = formulation(question).locator(RESPONSE_CONTROLS).filter(visible=True)
            fields = [describe_field(control) for control in controls.all()
                      if control.is_enabled() and control.get_attribute("readonly") is None]
            classes = (question.get_attribute("class") or "").split()
            field_types = {field["type"] for field in fields}
            rows = matching_rows(question).all()
            kind = "mixed" if fields else "unknown"
            options = []
            if "description" in classes:
                kind = "description"
            elif rows and len(rows) == len(fields) and field_types == {"select"}:
                kind = "matching"
                options = [
                    {"prompt": row.locator("td").first.inner_text().strip(), "options": field["options"]}
                    for row, field in zip(rows, fields)
                ]
            elif len(fields) == 1:
                kind = fields[0]["type"]
                options = fields[0]["options"]
            elif field_types == {"radio"} and len({field["name"] for field in fields}) == 1:
                kind = "radio"
            elif field_types == {"checkbox"} and "multianswer" not in classes:
                kind = "checkbox"
            if kind in {"radio", "checkbox"}:
                options = [field["label"] for field in fields]
            extracted.append({
                "index": index,
                "number": number.inner_text() if number.count() else None,
                "id": question.get_attribute("id"),
                "text": text.inner_text() if text.count() else question.inner_text(),
                "type": kind,
                "options": options,
                "fields": fields,
                "element": question,
            })
        return extracted

    def answer_radio(self, question: Locator, label: str) -> None:
        question.get_by_role("radio", name=label, exact=True).check()

    def answer_checkboxes(self, question: Locator, labels: list[str]) -> None:
        controls = [control for control in formulation(question).get_by_role("checkbox").all() if control.is_enabled()]
        resolved = {label_for(control): control for control in controls}
        if len(resolved) != len(controls) or not set(labels) <= resolved.keys() or not all(resolved):
            raise ValueError("Confira os rótulos das alternativas antes de marcar as respostas.")
        for label, control in resolved.items():
            control.set_checked(label in labels)

    def answer_matching(self, question: Locator, mapping: dict[str, str]) -> None:
        rows = matching_rows(question).all()
        resolved = {row.locator("td").first.inner_text().strip(): row.locator("select") for row in rows}
        if len(resolved) != len(rows) or not mapping.keys() <= resolved.keys():
            raise ValueError("Confira os enunciados das linhas de associação.")
        for prompt, label in mapping.items():
            resolved[prompt].select_option(label=label)

    def _navigation_control(self, *, finish: bool) -> Locator | None:
        form = self.page.locator("#responseform")
        control = form.locator("button[name='next']:visible, input[type='submit'][name='next']:visible").first
        destination = form.locator("input[name='nextpage']").first
        if control.is_visible() and destination.count():
            target = destination.get_attribute("value") or ""
            if re.fullmatch(r"-1|[0-9]+", target):
                return control if (target == "-1") == finish else None
        pattern = FINISH if finish else NEXT
        in_form = action(form, pattern)
        if in_form.is_visible():
            return in_form
        on_page = action(self.page, pattern)
        return on_page if on_page.is_visible() else None

    def next_page(self) -> bool:
        next_button = self._navigation_control(finish=False)
        if next_button is None:
            return False
        current = {"url": self.page.url, "questions": self.page.evaluate(PAGE_QUESTIONS)}
        next_button.click()
        self.page.wait_for_function(
            f"""previous => {{
                const questions = {PAGE_QUESTIONS};
                return questions.length > 0 && (location.href !== previous.url ||
                    JSON.stringify(questions) !== JSON.stringify(previous.questions));
            }}""",
            arg=current,
        )
        return True

    def finalize_and_submit(self) -> str:
        if not urlsplit(self.page.url).path.endswith("/summary.php"):
            if self._navigation_control(finish=False) is not None:
                raise RuntimeError("A tentativa ainda tem páginas seguintes.")
            finish_button = self._navigation_control(finish=True)
            if finish_button is None:
                raise RuntimeError("Confira na interface do Moodle como finalizar esta tentativa.")
            finish_button.click()
            self.page.wait_for_url("**/summary.php*", wait_until="domcontentloaded")

        summary = self.page.locator("table.quizsummaryofattempt")
        pending = summary.locator("tr.notyetanswered, tr.notanswered, tr.invalid, tr.todo")
        if not summary.locator("tbody tr:has(td)").count() or pending.count() or UNANSWERED.search(summary.inner_text()):
            raise RuntimeError("Verifique todas as respostas no resumo antes de enviar.")
        action(self.page, SUBMIT).click()
        action(self.page.locator(VISIBLE_MODAL), SUBMIT).click()
        self.page.wait_for_url("**/review.php*", wait_until="domcontentloaded")
        table = self.page.locator("table.quizreviewsummary").first
        return table.inner_text() if table.count() else ""
