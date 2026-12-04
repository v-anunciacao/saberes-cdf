# Fluxo no Moodle Saberes

## Material e atividades

Na página do curso, procure o **Módulo de Apoio** pelo título. **Conteúdo do curso em PDF** costuma abrir uma pasta `mod/folder`, enquanto **Apostila Acessível** pode abrir um recurso `mod/resource`. Volte à página inicial para listar os **Exercícios de Fixação**, o módulo de conclusão e a **Avaliação Final**. A interface indica quais atividades estão disponíveis.

## Questionários

- Abra a atividade `mod/quiz`. Para entrar, use **Continuar a tentativa iniciada** ou **Tentar responder o questionário agora**. Se o Moodle mostrar um diálogo, leia as condições e use **Iniciar tentativa**.
- Em cada `.que`, use `.qtext` para o enunciado e `.answer` para os controles. Associe cada opção ao rótulo do controle. Marque um rádio em múltipla escolha simples ou verdadeiro/falso. Em checkboxes, considere a condição do enunciado para decidir cada item. Em associações, use o enunciado e as opções de cada linha.
- Consulte a apostila e registre a página e a justificativa de cada escolha. Em questões com exceções, negações ou termos parecidos, confira o trecho inteiro e o contexto.
- Após cada página, procure **Próxima página** ou **Página seguinte**. Conte as questões pela navegação do Moodle. Use **Finalizar tentativa** ao terminar o questionário.
- Em `summary.php`, verifique todas as linhas e retorne à tentativa se houver respostas em branco ou incompletas. Para concluir quando solicitado, clique em **Enviar tudo e terminar** e confirme pelo botão visível dentro do diálogo. Se uma sobreposição bloquear o botão, aguarde o diálogo e inspecione a ação habilitada. Verifique a tela de revisão ou a nota após o envio.

O módulo [quiz_engine.py](../scripts/quiz_engine.py) oferece `QuizEngine(page)`, `extract_page_questions()`, `answer_radio`, `answer_checkboxes`, `answer_matching` e `next_page()`. `extract_page_questions()` devolve o texto e os rótulos detectados para fundamentação pelo agente. Para preencher uma questão, passe o `element` devolvido e os rótulos correspondentes às respostas escolhidas. Em tipos ou temas que o motor não detectar, inspecione os controles pelo navegador. `finalize_and_submit()` envia a tentativa ao Moodle após checar se há página seguinte e se o resumo indica respostas pendentes.

## Enquete institucional

Após os exercícios, procure **Avalie o Curso** no módulo de conclusão, normalmente `mod/questionnaire` ou `mod/feedback`. Clique em **Responda às perguntas**. Use as opiniões do usuário em escalas, menus, rádios, checkboxes e campos de texto. Na página seguinte, verifique se o Moodle aceitou os campos antes de avançar de novo. Após o envio, procure a mensagem de confirmação ou o estado de conclusão.

O módulo [survey_engine.py](../scripts/survey_engine.py) oferece `start_survey(page)` e `advance_survey(page)` para formulários com os rótulos de avanço e envio reconhecidos. O agente fornece as respostas e verifica o estado exibido.

## Boletim e certificado

Após a **Avaliação Final**, confira o resultado na revisão ou no **Boletim de notas** em `grade/report/user/index.php`. A atividade **CERTIFICADO** pode usar `mod/certificate` ou `mod/customcert`. Verifique a disponibilidade e os critérios apresentados pelo próprio curso, inclusive a data de emissão quando houver.
