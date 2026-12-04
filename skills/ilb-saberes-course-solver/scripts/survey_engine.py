"""Navegação da enquete do Saberes após o preenchimento das respostas."""

import re

from playwright.sync_api import Page

from quiz_engine import action

START = re.compile(r"responda às perguntas|responder às perguntas", re.IGNORECASE)
NEXT = re.compile(r"^próxima página|^página seguinte", re.IGNORECASE)
SUBMIT = re.compile(r"^enviar (a |o )?(enquete|questionário)|^submeter", re.IGNORECASE)


def start_survey(page: Page) -> None:
    start = action(page, START)
    if start.is_visible():
        start.click()


def advance_survey(page: Page) -> str:
    form = page.locator("#region-main")
    for step, label in (("next", NEXT), ("submitted", SUBMIT)):
        button = action(form, label)
        if button.is_visible():
            button.click()
            validation_errors = form.locator("[aria-invalid='true']:visible, .invalid-feedback:visible")
            if validation_errors.count():
                raise RuntimeError("A enquete tem campos com validação pendente.")
            return step
    raise RuntimeError("Confira os controles de avanço ou envio na interface da enquete.")
