# Fluxo no Moodle Saberes

## Material e atividades

Na página do curso, procure o **Módulo de Apoio** pelo título. **Conteúdo do curso em PDF** costuma abrir uma pasta `mod/folder`, enquanto **Apostila Acessível** pode abrir um recurso `mod/resource`. Volte à página inicial para identificar as atividades, os nomes usados naquele curso e as condições de acesso que o Moodle exibir.

## Questionários

- Abra a atividade `mod/quiz`. Para entrar, use **Continuar a tentativa iniciada** ou **Tentar responder o questionário agora**. Se o Moodle mostrar um diálogo, leia as condições e use **Iniciar tentativa**.
- Em cada `.que`, leia `.qtext` e procure os controles na formulação inteira. Os campos também podem aparecer no meio do texto. Trate blocos **Descrição** como instruções ou contexto para as questões.
- Para múltipla escolha e verdadeiro/falso, confira os rótulos dos rádios e checkboxes. Para listas e associações, relacione cada opção ao enunciado do campo ou da linha. Em respostas curtas, numéricas e discursivas, siga o formato solicitado, inclusive unidade e campos complementares. Em tipos compostos, avalie cada subitem antes de avançar. Para editores ricos, anexos, arrastar e soltar ou componentes de plugins, inspecione e use a interface do navegador. [Tipos de questão no Moodle](https://docs.moodle.org/501/en/question_types)
- Consulte a apostila e registre a página e a justificativa de cada escolha. Em questões com exceções, negações ou termos parecidos, confira o trecho inteiro e o contexto.
- Use os controles do formulário da tentativa para salvar a página atual e avançar. A navegação do Moodle e os cards exibidos indicam a quantidade e a ordem das questões. Se o formulário oferecer **Finalizar tentativa**, abra o resumo e confira se ele cobre todas as questões, inclusive as de páginas anteriores.
- Em `summary.php`, verifique as linhas de status e retorne à tentativa se houver respostas em branco ou incompletas e o Moodle permitir voltar. Para concluir quando solicitado, clique em **Enviar tudo e terminar** e confirme pelo botão visível dentro do diálogo. Se uma sobreposição bloquear o botão, aguarde o diálogo e inspecione a ação habilitada. Verifique a tela de revisão ou a nota após o envio.

O módulo [quiz_engine.py](../scripts/quiz_engine.py) oferece `QuizEngine(page)`. `extract_page_questions()` devolve os blocos visíveis da página. `index` é a posição dentro da página e `number` é a numeração quando exibida pelo Moodle. `fields` lista os controles editáveis detectados, seus rótulos, opções e locators. Use `answer_radio`, `answer_checkboxes` e `answer_matching` para os formatos correspondentes. Use o locator do campo para preencher respostas abertas e selecionar opções em questões compostas. Em blocos marcados `unknown` ou com controles especiais, inspecione a interface.

`next_page()` salva a página pelo formulário e retorna `True` após a mudança. Se retornar `False`, confira o controle de finalização exibido. `finalize_and_submit()` abre o resumo pelo formulário quando disponível e verifica se ele indica respostas pendentes antes de enviar.

## Enquete institucional

Se o curso apresentar **Avalie o Curso** ou outra enquete, abra a atividade, normalmente `mod/questionnaire` ou `mod/feedback`. Use as opiniões do usuário nos controles disponíveis, como escalas, menus, rádios, checkboxes ou campos de texto. Ao avançar, confira se o Moodle aceitou os campos e se o formulário abriu outra página ou confirmou o envio.

O módulo [survey_engine.py](../scripts/survey_engine.py) oferece `start_survey(page)` e `advance_survey(page)` para formulários com os rótulos de avanço e envio reconhecidos. O agente fornece as respostas e verifica o estado exibido.

## Boletim e certificado

Após a **Avaliação Final**, confira o resultado na revisão ou no **Boletim de notas** em `grade/report/user/index.php`. A atividade **CERTIFICADO** pode usar `mod/certificate` ou `mod/customcert`. Verifique a disponibilidade e os critérios apresentados pelo próprio curso, inclusive a data de emissão quando houver.
