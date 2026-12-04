---
name: ilb-saberes-course-solver
description: Auxilia em cursos autoinstrucionais do Saberes (ILB do Senado Federal). Use para coletar apostilas em PDF, fundamentar respostas de exercícios e avaliações do Moodle, navegar pela enquete institucional ou consultar notas e certificados.
metadata:
  author: Cline AI
  version: "1.2.0"
---

# Cursos do Saberes (ILB)

Trabalhe no curso indicado pelo usuário em `saberes.senado.leg.br`. Use o ID em `course/view.php?id=...`. Para conectar a ferramenta do agente a uma sessão existente ou usar os scripts locais com Python 3.10+ e Playwright, consulte [Navegadores e perfis](references/browser-setup.md). Caso só tenha acesso à apostila, fundamente as respostas no material e indique os passos que dependem da sessão do usuário.

Use a interface de cada curso para identificar as atividades disponíveis. Em cada tentativa, descubra a quantidade de questões, a paginação e os campos de resposta conforme eles aparecem. A mesma página pode ter questões com formatos diferentes e blocos informativos.

1. Na página inicial do curso, abra o **Módulo de Apoio** e localize **Conteúdo do curso em PDF** ou **Apostila Acessível**. Use [o coletor](scripts/course_automator.py) quando puder executar Python. Guarde o número das páginas relevantes para conferir as respostas.
2. Nos **Exercícios de Fixação**, leia o enunciado inteiro e fundamente a resposta na apostila. Identifique os controles de cada questão e confira cada subitem nos formatos compostos. Cite a página quando apresentar a fundamentação e indique as dúvidas que o material deixa em aberto.
3. Na enquete **Avalie o Curso**, use as informações e opiniões fornecidas pelo usuário. Confira as escalas, menus e campos de cada página antes do envio, quando solicitado.
4. Na **Avaliação Final**, avance enquanto o questionário oferecer uma página seguinte. Confira no resumo o status de todas as respostas antes de enviar. Consulte na própria atividade as tentativas disponíveis e os critérios do curso. [Guia do Moodle](references/course-workflow.md)
5. Quando solicitado, consulte o **Boletim de notas** e **CERTIFICADO**. Informe a nota, o estado da emissão e o prazo que a plataforma exibir.

O [guia do Moodle](references/course-workflow.md) detalha os controles e os scripts de apoio para questionários, enquete e verificação final.
