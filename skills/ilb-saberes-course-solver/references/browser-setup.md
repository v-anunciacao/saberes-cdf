# Navegadores e perfis

Use a ferramenta de navegação do agente quando ela oferecer acesso à sessão do usuário, inspeção dos controles e downloads. A sessão dessa ferramenta pode viver em outra máquina. Para uma sessão local que o agente possa controlar por Python, use o modo gerenciado ou CDP.

## Modo gerenciado

A partir da pasta da skill, instale o runtime com `python scripts/setup_runtime.py --browser firefox`, trocando `firefox` pela opção desejada. O comando aceita `--browser` várias vezes. `chromium`, `firefox` e `webkit` baixam os binários do Playwright. `msedge` e `chrome` usam o navegador instalado no sistema. No Linux, `--with-deps` também instala bibliotecas do sistema para os motores baixados e pode exigir privilégios locais. [Navegadores do Playwright](https://playwright.dev/python/docs/browsers)

Use o Python que o instalador imprimir para rodar `scripts/course_automator.py --course-id ID --browser firefox --output /caminho/do/material`. O padrão é `chromium`. O perfil dedicado fica em `~/.saberes-cdf/profiles/`, separado por navegador. `--profile` seleciona outro diretório exclusivo e `SABERES_HOME` muda a raiz do runtime e dos perfis padrão. Entre no Saberes na primeira execução e aguarde o curso aparecer. `--headless` é adequado quando o perfil já tem sessão válida.

Firefox e WebKit do Playwright são builds próprios. [Compatibilidade do Playwright](https://playwright.dev/python/docs/browsers#configure-browsers)

- Para o **Firefox instalado**, use a ferramenta de navegação do agente, o Firefox MCP da Mozilla ou um cliente WebDriver com geckodriver. Abra o curso no contexto escolhido e entre nele. Se quiser manter a sessão entre execuções, use um perfil dedicado que a ferramenta possa reutilizar. [Firefox MCP](https://firefox-source-docs.mozilla.org/ai-agent-tools/firefox-mcp.html) · [Geckodriver](https://firefox-source-docs.mozilla.org/testing/geckodriver/)
- Para o **Safari instalado no macOS**, use uma ferramenta compatível com o Safari MCP ou WebDriver quando disponível. Para WebDriver, habilite **Allow remote automation** nos ajustes de desenvolvedor ou execute `safaridriver --enable`, e use um cliente compatível. Para operar uma janela que já esteja aberta, use uma ferramenta de controle visual que tenha acesso à janela. [Recursos de desenvolvedor do Safari](https://developer.apple.com/documentation/safari-developer-tools) · [WebDriver no macOS](https://developer.apple.com/documentation/safari-developer-tools/macos-enabling-webdriver)

Nesses modos, use os controles da interface descritos no [guia do Moodle](course-workflow.md). Baixe a apostila com a ferramenta escolhida e use `extract_pdf_text` de [pdf_collector.py](../scripts/pdf_collector.py) para extrair o texto localmente.

Para um Chromium alternativo como Brave, Vivaldi ou Opera, tente `--browser chromium --executable /caminho/do/navegador`. A versão e as políticas locais podem afetar a integração. Se a instalação oferecer depuração CDP, use o modo abaixo. [API de lançamento do Playwright](https://playwright.dev/python/docs/api/class-browsertype#browser-type-launch-persistent-context)

## Sessão Chromium existente por CDP

Inicie o navegador com uma porta local e um diretório de perfil dedicado. Abra o curso e entre normalmente. No Windows, exemplos para Edge e Chrome são:

```powershell
& "${env:ProgramFiles(x86)}/Microsoft/Edge/Application/msedge.exe" --remote-debugging-port=7622 --user-data-dir="$env:LOCALAPPDATA/saberes-cdf/cdp-edge"
& "$env:ProgramFiles/Google/Chrome/Application/chrome.exe" --remote-debugging-port=9222 --user-data-dir="$env:LOCALAPPDATA/saberes-cdf/cdp-chrome"
```

No macOS ou Linux, ajuste o nome do executável conforme a instalação:

```sh
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir="$HOME/.saberes-cdf/cdp-chrome"
chromium --remote-debugging-port=9222 --user-data-dir="$HOME/.saberes-cdf/cdp-chromium"
```

Use `python scripts/setup_runtime.py --browser chrome` para preparar somente as dependências Python. Com o Python do runtime, execute `scripts/course_automator.py --course-id ID --cdp-url http://127.0.0.1:9222`, ajustando a porta. A forma anterior com `PORTA ID` como argumentos posicionais também funciona a partir desse caminho. O coletor reaproveita a aba do curso se ela já estiver aberta. Ele abre outra aba se necessário e mantém a sessão externa em execução.

- Se a conexão falhar, confira a porta e teste `http://127.0.0.1:PORTA/json/version`. Use outra porta se já estiver ocupada.
- Use um perfil separado de suas sessões pessoais e mantenha o endpoint no loopback. O Chrome exige um diretório de dados de usuário separado para respeitar as opções de depuração remota em instalações comuns. [Chrome DevTools](https://developer.chrome.com/blog/remote-debugging-port)
- Se o perfil dedicado estiver ocupado, feche a janela que o usa ou selecione outro perfil específico para a skill.
- CDP é um modo do Chromium. Para Firefox ou WebKit, inicie um navegador gerenciado ou use a ferramenta de navegação já disponível no agente. [API CDP do Playwright](https://playwright.dev/python/docs/api/class-browsertype#browser-type-connect-over-cdp)

## Downloads

Os scripts usam os cookies da sessão para fazer requisições ao domínio da página do curso. Se a interface estiver em outro domínio, o recurso estiver disponível apenas pelo visualizador ou existir mais de uma apostila, confirme o item na interface e baixe o material relevante com a ferramenta de navegador. O coletor salva o primeiro PDF identificado quando a pasta é baixada como ZIP. Se o arquivo contiver páginas digitalizadas sem texto, consulte o visualizador ou aplique OCR ao arquivo local.
