# Saberes CDF

Skill de agente para cursos autoinstrucionais da plataforma [Saberes, do Instituto Legislativo Brasileiro](https://saberes.senado.leg.br/). O coletor baixa a apostila e extrai o texto por página. A skill orienta o agente a descobrir as atividades, a paginação e os tipos de resposta de cada curso, fundamentar as respostas na apostila e consultar o boletim e o certificado.

## Instalar a skill

Para Codex, Claude Code, Cursor e outros clientes que adotam o formato Agent Skills, execute na pasta do projeto com Node.js 22.20 ou posterior. O CLI instala a skill nos agentes que detectar no ambiente. [CLI Skills](https://github.com/vercel-labs/skills)

```sh
npx --yes skills add v-anunciacao/saberes-cdf --skill ilb-saberes-course-solver --yes
```

Adicione `--agent codex claude-code cursor` para selecionar clientes ou `--global` para instalar no usuário. No Windows, use `npx.cmd` se o PowerShell bloquear o wrapper `npx.ps1`.

### Sem Node.js

Baixe o [ZIP da skill](https://github.com/v-anunciacao/saberes-cdf/releases/latest/download/ilb-saberes-course-solver.zip) ou clone o repositório. Em um agente que importa ZIP, use o arquivo inteiro. Por exemplo, no Claude, abra **Customize → Skills → Upload a skill**. [Instruções do Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)

Em um agente que carrega skills do disco, extraia o ZIP e execute o comando abaixo a partir do projeto de destino. `--target` recebe a pasta de skills reconhecida pelo agente.

```sh
python "/caminho/ilb-saberes-course-solver/scripts/install_skill.py" --target .agents/skills
```

O argumento `--target` pode ser omitido para `.agents/skills`. Exemplos de outros destinos são `.claude/skills` para Claude Code e `.cursor/skills` para Cursor. Use `python3` se o executável `python` estiver ausente no macOS ou Linux. Se o agente oferece apenas chat, forneça o conteúdo de `SKILL.md`, a referência necessária e o texto da apostila. A navegação autenticada requer que o agente tenha acesso à sessão ou que o usuário conduza as etapas na interface. [Agent Skills](https://agentskills.io/specification)

### Preparar e executar o coletor

A instalação da skill registra as instruções no agente. Para usar os scripts, execute a partir da pasta instalada ou extraída. O instalador requer Python 3.10 ou posterior e prepara dependências e navegador em uma única etapa.

```sh
python scripts/setup_runtime.py
```

O instalador imprime o caminho do Python isolado. Use o ID exibido no endereço `course/view.php?id=...` do seu curso. Se o Saberes pedir login, entre na janela que foi aberta.

**Windows PowerShell**

```powershell
& "$env:USERPROFILE/.saberes-cdf/.venv/Scripts/python.exe" scripts/course_automator.py --course-id 3558
```

**macOS ou Linux**

```sh
"$HOME/.saberes-cdf/.venv/bin/python" scripts/course_automator.py --course-id 3558
```

Os arquivos são gravados em `curso_material/3558/` no diretório atual. Use `--output` para escolher outra pasta, como um diretório dedicado fora da pasta de instalação da skill. Fora do exemplo, use o ID do curso desejado. O CLI lista as atividades visíveis. O agente usa a referência do Moodle para responder e navegar pelas etapas autorizadas.

## Navegadores

| Navegador | Opção do coletor | Preparação |
| --- | --- | --- |
| Chromium do Playwright | `--browser chromium` | `python scripts/setup_runtime.py` |
| Microsoft Edge | `--browser msedge` | Instalar o Edge no sistema e executar `python scripts/setup_runtime.py --browser msedge` |
| Google Chrome | `--browser chrome` | Instalar o Chrome no sistema e executar `python scripts/setup_runtime.py --browser chrome` |
| Firefox do Playwright | `--browser firefox` | `python scripts/setup_runtime.py --browser firefox` |
| WebKit do Playwright | `--browser webkit` | `python scripts/setup_runtime.py --browser webkit` |
| Brave, Vivaldi, Opera e outros derivados de Chromium | `--browser chromium --executable CAMINHO` ou `--cdp-url URL` | Compatibilidade depende da versão e do suporte oferecido pelo navegador |

Para conectar a uma sessão aberta no Edge, Chrome ou outro Chromium, consulte [Navegadores e perfis](skills/ilb-saberes-course-solver/references/browser-setup.md). A mesma referência cobre Safari e Firefox de uso diário por ferramentas de navegador que ofereçam esses motores. [Navegadores do Playwright](https://playwright.dev/python/docs/browsers)

## Desenvolvimento

A pasta [skills/ilb-saberes-course-solver](skills/ilb-saberes-course-solver) é o pacote usado pelo instalador. Os testes usam um servidor local com páginas e material de exemplo.

```sh
python -m pip install -r skills/ilb-saberes-course-solver/requirements.txt
python -m playwright install chromium firefox webkit
python -m unittest discover -s tests -v
```
