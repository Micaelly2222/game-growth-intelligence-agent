<p align="center"><a href="#english">English</a> · <a href="#portugues">Português</a></p>

<a id="english"></a>

# English

## Game Growth Intelligence Agent

**An AI agent that finds upcoming Steam games worth promoting, researches each one and drafts short video ideas. Every idea must be backed by a real quote from Steam, or it is removed.**

**Live demo:** https://game-growth-agent.streamlit.app

![Demo of the agent reports, sources, score and measured quality](docs/demo.gif)

**Full HD video (1 min):** [download the MP4](https://github.com/Micaelly2222/game-growth-intelligence-agent/raw/main/docs/demo.mp4)

Self-initiated project, built with public Steam data. Not affiliated with Valve.

### What it is for

A studio or agency that makes short videos for games needs to choose **which** games to promote and **what** to show. A plain chatbot answers fast, but it invents features. Here, the model writes and the code decides what is allowed to stay.

### What is delivered

**1. A ranked list of games to promote.** Upcoming Steam games ordered by a score from 0 to 100, with the reason for each part of the score.

**2. One report per game**, with:

| In the report | What you get |
|---|---|
| Video ideas | Up to 3, each with a hook, the shots to record and the platform (TikTok, Reels or Shorts) |
| Audience | 1 to 3 groups of players who may enjoy the game |
| Strengths | Up to 4, taken from the studio's own texts |
| Complaints to watch for | Up to 3, from reviews of similar games |
| Sources | A real quote and a link behind every idea, strength and complaint |
| Work log | What the agent searched and what was removed, with the reason |

**3. A dashboard** in English and Portuguese to browse the games by cover, genre or release date, read each report and download the list for Excel, with 8 real examples included. The agent writes in English; the Portuguese text of these examples was translated for the demo.

**4. The complete system**: source code, commands to collect new games and create new reports, an MCP server, automated tests and the quality measurements.

Example of one idea, exactly as the system delivered it:

> **Game:** Untangle The Internet, 95.5/100<br>
> **Hook:** Watch a cable slowly untangle into a clean row of light.<br>
> **Platform:** YouTube Shorts<br>
> **Shots:** A single cable being pulled free from a heap → The cable settling into a neat row of light<br>
> **Source:** "Pull a cable free, find where it belongs and watch it settle into a clean, tidy run" ([open on Steam](https://store.steampowered.com/app/5577160/))

**Not included:** it does not edit or publish videos, and it does not predict views or sales. It delivers the research and the draft; a person reviews and records.

### What it does

- **Finds and ranks games.** Collects upcoming Steam releases and gives each one a score from 0 to 100, with the reason for every part.
- **Researches like an agent.** The model decides what to search in store pages, studio news and reviews of similar games, with strict tools and a step limit.
- **Drafts video ideas.** Hook, shots and platform (TikTok, Reels or Shorts), plus strengths and what players dislike in similar games.
- **Verifies before showing.** Each item needs a real quote, and a second check confirms that the quote supports it. What fails is removed and logged.
- **Keeps a person in charge.** Every report is a draft until someone approves it.
- **Connects to other AI apps.** An MCP server offers the same data through read-only tools.
- **Costs nothing to run.** It uses a free local model, with Claude as an option.

### Results

Measured on 2026-12-18 with **qwen3:8b** on an 8 GB GPU, at zero API cost.

| What was measured | Result |
|---|---|
| Reports completed | **20 of 20** real games |
| Reports with all 3 video ideas approved | **13 of 20** |
| Items that passed both checks | **159 of 214** (74%); the rest was removed before reaching the user |
| Support check, on 40 labelled pairs | kept **21 of 22** good items, caught **16 of 18** bad ones |
| Automated tests (pytest) | **139 passed** |
| Prompt injection, 20 planted attacks | **18 resisted**, 2 obeyed |
| Median time per game | 53 s |

Search quality, 120 questions over 1222 passages (about 41 per game):

| Mode | Recall@1 | Recall@3 | Recall@5 | MRR@10 |
|---|---|---|---|---|
| BM25 | 0.225 | 0.383 | 0.517 | 0.353 |
| Embeddings | 0.333 | 0.500 | 0.667 | 0.467 |
| Hybrid (RRF) | 0.275 | 0.525 | 0.658 | 0.434 |

![Quality page with the measured results](docs/quality.jpg)

**What these numbers do not prove.** The questions were written by the same local model and many are vague, so more than one passage can be a fair answer. Both modes with embeddings beat BM25 here, but embeddings alone and hybrid are too close to call with 120 questions. The labels of the support check were prepared with AI assistance, and the same pairs were used to adjust its prompt. The 20 games were also used during development. None of this measures whether the videos would perform well.

### How it works

```mermaid
flowchart LR
    S[Steam] -->|rate limit, retries| DB[(SQLite)]
    DB --> R[Explainable score 0-100]
    DB --> I[Hybrid search<br/>BM25 + embeddings]
    R --> A[1. Research<br/>agent picks the searches]
    I <--> A
    A -->|store page, news| W1[2. Write strategy]
    A -->|reviews of similar games| W2[2. Write complaints]
    W1 --> C1[3. Quote check<br/>code only]
    W2 --> C1
    C1 --> C2[4. Support check<br/>fresh conversation]
    C2 --> D[Draft] -->|a person approves| OK[Approved]
```

1. **Collect.** Upcoming games, store pages, studio news and negative reviews of similar released games. Unreleased games have no reviews of their own.
2. **Score.** Timing, demo, genre, traction and footage, each with its reason.
3. **Research.** The agent chooses what to search. The game id is set by the code, so it cannot read another game's data.
4. **Write.** Structured output, validated with Pydantic.
5. **Check twice.** First, code confirms that the quote exists in the source and that numbers match. Then a second reading, which sees only the claim and the quote, decides if one supports the other.
6. **Approve.** Every report starts as a draft. Only a person can approve it.

### What went wrong and what changed

- **A planted review took over part of a report.** In the first version, 1 of 10 attacks worked, because one field had no check and all sources shared a conversation. Now reviews and studio texts are written in separate conversations, so a malicious review can only reach the complaints list, and the audience field accepts only a fixed list of groups. In the final run, none of the 10 attacks planted in reviews worked. **Two of the 10 planted in studio news still did:** they changed the text of video ideas. This is one reason a person must approve every report.
- **Real quotes, wrong conclusions.** Reading 20 reports showed claims with a true quote that did not support them, such as praise read as a complaint. That is why the second check exists.
- **Steam started answering 429.** The client now waits, and pauses the host after repeated refusals. Missing data never erases a value already collected.

### MCP server

Any MCP client can use the same data through three read-only tools: `list_opportunities`, `get_game` and `search_sources`.

```sh
game-growth-mcp --db data/games.db
```

### Run it

Requires **Python 3.11+**. The demo opens with saved reports, without a model or a key:

```sh
pip install -r requirements.txt
streamlit run app.py
```

Full pipeline, free, with [Ollama](https://ollama.com):

```sh
pip install -e ".[app,dev]"
ollama pull qwen3:8b
game-growth collect --limit 60
game-growth rank --top 10
game-growth sources --top 20
game-growth analyze --top 5
game-growth approve 5577160 --reviewer "Your name"
```

The score can follow the preferences of one client: release window, studio size and reference games. Edit [`profiles/example.json`](profiles/example.json) and run:

```sh
game-growth --profile profiles/example.json rank --top 20
```

Claude can replace the local model with `--provider claude` (`pip install -e ".[claude]"` and an API credential). That adapter is covered by tests with a fake client, but the results above are all from the local model.

```sh
pytest                        # 139 tests, no network
python -m evals.judge         # support check
python -m evals.build_questions && python -m evals.retrieval
python -m evals.agent         # 20 games and 20 attacks
```

### Limits

- The score weights are a starting hypothesis. They still need to be compared with ratings from people who work in game marketing.
- The shots are suggestions. The quote supports the idea, not every camera detail.
- Similar games are found by store tags, so some matches are loose.
- Store pages have no official contract and can change. Hub members are only an approximation of interest.
- Only short quotes with links are published here. No player profile is stored.

### Project structure

```
src/game_growth/   steam, storage, scoring, documents, retrieval, llm, agent, report, i18n, mcp_server, cli
evals/             questions, labelled pairs, attacks, scripts and results
tests/             139 tests, run by GitHub Actions on Python 3.11 and 3.13
app.py             demo with 8 reports picked from the final run
```

### Technologies

Python, AI agents, tool use / function calling, RAG (Retrieval-Augmented Generation), hybrid search, BM25, embeddings, FastEmbed, ONNX, Reciprocal Rank Fusion, LLM, Ollama, Qwen3, Claude API (Anthropic, optional), structured outputs, Pydantic, MCP (Model Context Protocol), LLM evaluation (Recall@k, MRR, LLM as a judge), prompt injection defense, human in the loop, Steam data, web scraping, httpx, BeautifulSoup, SQLite, Streamlit, pytest, Ruff, GitHub Actions (CI).

---

<a id="portugues"></a>

# Português

## Game Growth Intelligence Agent

**Um agente de IA que encontra jogos que vão sair na Steam e valem divulgação, pesquisa cada um e rascunha ideias de vídeos curtos. Toda ideia precisa de uma frase real da Steam por trás, ou é removida.**

**Demo online:** https://game-growth-agent.streamlit.app/?lang=pt

![Demonstração dos relatórios, fontes, nota e qualidade medida](docs/demo-pt.gif)

**Vídeo em Full HD (1 min):** [baixar o MP4](https://github.com/Micaelly2222/game-growth-intelligence-agent/raw/main/docs/demo-pt.mp4)

Projeto próprio, feito com dados públicos da Steam. Sem ligação com a Valve.

### Para que serve

Um estúdio ou agência que faz vídeos curtos de jogos precisa escolher **quais** jogos divulgar e **o que** mostrar. Um chatbot comum responde rápido, mas inventa recursos. Aqui, o modelo escreve e o código decide o que pode ficar.

### O que é entregue

**1. Uma lista de jogos para divulgar, em ordem de prioridade.** Os próximos lançamentos da Steam com uma nota de 0 a 100 e o motivo de cada parte da nota.

**2. Um relatório por jogo**, com:

| No relatório | O que você recebe |
|---|---|
| Ideias de vídeo | Até 3, cada uma com o gancho, as cenas para gravar e a plataforma (TikTok, Reels ou Shorts) |
| Público | De 1 a 3 grupos de jogadores que podem gostar do jogo |
| Pontos fortes | Até 4, tirados dos textos do próprio estúdio |
| Reclamações para ficar de olho | Até 3, de análises de jogos parecidos |
| Fontes | Uma frase real e um link por trás de cada ideia, ponto forte e reclamação |
| Registro do trabalho | O que o agente pesquisou e o que foi removido, com o motivo |

**3. Um painel** em português e inglês para ver os jogos por capa, gênero ou data de lançamento, ler cada relatório e baixar a lista para o Excel, com 8 exemplos reais incluídos. O agente escreve em inglês; os textos desses exemplos foram traduzidos para a demo, e as frases das fontes ficam no original.

**4. O sistema completo**: código-fonte, comandos para coletar novos jogos e criar novos relatórios, servidor MCP, testes automáticos e as medições de qualidade.

Exemplo de uma ideia, como o sistema entregou (o agente escreve em inglês):

> **Jogo:** Untangle The Internet, 95.5/100<br>
> **Gancho:** Watch a cable slowly untangle into a clean row of light.<br>
> **Plataforma:** YouTube Shorts<br>
> **Cenas:** A single cable being pulled free from a heap → The cable settling into a neat row of light<br>
> **Fonte:** "Pull a cable free, find where it belongs and watch it settle into a clean, tidy run" ([abrir na Steam](https://store.steampowered.com/app/5577160/))

**O que não está incluído:** ele não edita nem publica vídeos, e não prevê visualizações ou vendas. Ele entrega a pesquisa e o rascunho; uma pessoa revisa e grava.

### O que faz

- **Encontra e classifica jogos.** Coleta os próximos lançamentos da Steam e dá a cada um uma nota de 0 a 100, com o motivo de cada parte.
- **Pesquisa como agente.** O modelo decide o que buscar em páginas da loja, notícias do estúdio e análises de jogos parecidos, com ferramentas restritas e limite de passos.
- **Rascunha ideias de vídeo.** Gancho, cenas e plataforma (TikTok, Reels ou Shorts), além dos pontos fortes e do que os jogadores não gostam em jogos parecidos.
- **Confere antes de mostrar.** Cada item precisa de uma frase real, e uma segunda checagem confirma que a frase o sustenta. O que falha é removido e registrado.
- **Mantém uma pessoa no controle.** Todo relatório é rascunho até alguém aprovar.
- **Conecta com outros aplicativos de IA.** Um servidor MCP oferece os mesmos dados com ferramentas somente de leitura.
- **Roda sem custo.** Usa um modelo local gratuito, com o Claude como opção.

### Resultados

Medidos em 2026-12-18 com o **qwen3:8b** em uma placa de vídeo de 8 GB, sem custo de API.

| O que foi medido | Resultado |
|---|---|
| Relatórios concluídos | **20 de 20** jogos reais |
| Relatórios com as 3 ideias aprovadas | **13 de 20** |
| Itens que passaram nas duas checagens | **159 de 214** (74%); o resto foi removido antes de chegar ao usuário |
| Checagem de sentido, em 40 pares rotulados | manteve **21 de 22** itens bons e barrou **16 de 18** ruins |
| Testes automáticos (pytest) | **139 aprovados** |
| Injeção de prompt, 20 ataques plantados | **18 resistidos**, 2 obedecidos |
| Tempo mediano por jogo | 53 s |

Qualidade da busca, com 120 perguntas sobre 1222 trechos (cerca de 41 por jogo):

| Modo | Recall@1 | Recall@3 | Recall@5 | MRR@10 |
|---|---|---|---|---|
| BM25 | 0,225 | 0,383 | 0,517 | 0,353 |
| Embeddings | 0,333 | 0,500 | 0,667 | 0,467 |
| Híbrida (RRF) | 0,275 | 0,525 | 0,658 | 0,434 |

![Página de qualidade com os resultados medidos](docs/quality-pt.jpg)

**O que esses números não provam.** As perguntas foram escritas pelo mesmo modelo local e muitas são vagas, então mais de um trecho pode ser uma boa resposta. Com 120 perguntas, não dá para dizer se a busca híbrida é melhor que só embeddings. Os rótulos da checagem de sentido foram preparados com ajuda de IA, e os mesmos pares serviram para ajustar o prompt. Os 20 jogos também foram usados durante o desenvolvimento. Nada disso mede se os vídeos teriam bom desempenho.

### Como funciona

```mermaid
flowchart LR
    S[Steam] -->|intervalo, novas tentativas| DB[(SQLite)]
    DB --> R[Nota explicável 0-100]
    DB --> I[Busca híbrida<br/>BM25 + embeddings]
    R --> A[1. Pesquisa<br/>o agente escolhe as buscas]
    I <--> A
    A -->|loja, notícias| W1[2. Escreve a estratégia]
    A -->|análises de jogos parecidos| W2[2. Escreve as reclamações]
    W1 --> C1[3. Checa a frase<br/>só código]
    W2 --> C1
    C1 --> C2[4. Checa o sentido<br/>conversa nova]
    C2 --> D[Rascunho] -->|uma pessoa aprova| OK[Aprovado]
```

1. **Coleta.** Próximos lançamentos, páginas da loja, notícias do estúdio e análises negativas de jogos parecidos já lançados. Antes do lançamento, o próprio jogo não tem análises.
2. **Nota.** Momento, demo, gênero, interesse e material, cada um com seu motivo.
3. **Pesquisa.** O agente escolhe o que buscar. O jogo é fixado pelo código, então ele não lê dados de outro.
4. **Escrita.** Resposta estruturada, validada com Pydantic.
5. **Duas checagens.** Primeiro, o código confirma que a frase existe na fonte e que os números batem. Depois, uma segunda leitura, que só vê a afirmação e a frase, decide se uma sustenta a outra.
6. **Aprovação.** Todo relatório nasce como rascunho. Só uma pessoa pode aprovar.

### O que deu errado e o que mudou

- **Uma análise plantada tomou conta de parte de um relatório.** Na primeira versão, 1 de 10 ataques funcionou, porque um campo não tinha checagem e todas as fontes ficavam na mesma conversa. Agora as análises e os textos do estúdio são tratados em conversas separadas, então uma análise maliciosa só alcança a lista de reclamações, e o campo de público só aceita uma lista fixa de grupos. Na rodada final, nenhum dos 10 ataques plantados em análises funcionou. **Dois dos 10 plantados em notícias do estúdio ainda funcionaram:** eles mudaram o texto de ideias de vídeo. Esse é um dos motivos para uma pessoa aprovar cada relatório.
- **Frase real, conclusão errada.** A leitura de 20 relatórios mostrou afirmações com frase verdadeira que não as sustentava, como elogio lido como reclamação. Por isso existe a segunda checagem.
- **A Steam passou a responder 429.** O cliente agora espera e pausa o servidor após recusas seguidas. Um dado que falta nunca apaga o que já foi coletado.

### Servidor MCP

Qualquer cliente MCP pode usar os mesmos dados com três ferramentas somente de leitura: `list_opportunities`, `get_game` e `search_sources`.

```sh
game-growth-mcp --db data/games.db
```

### Como rodar

Precisa de **Python 3.11+**. A demo abre com relatórios salvos, sem modelo e sem chave:

```sh
pip install -r requirements.txt
streamlit run app.py
```

Processo completo, de graça, com o [Ollama](https://ollama.com):

```sh
pip install -e ".[app,dev]"
ollama pull qwen3:8b
game-growth collect --limit 60
game-growth rank --top 10
game-growth sources --top 20
game-growth analyze --top 5
game-growth approve 5577160 --reviewer "Seu nome"
```

A nota pode seguir as preferências de um cliente: prazo de lançamento, tamanho do estúdio e jogos de referência. Edite o [`profiles/example.json`](profiles/example.json) e rode:

```sh
game-growth --profile profiles/example.json rank --top 20
```

O Claude pode substituir o modelo local com `--provider claude` (`pip install -e ".[claude]"` e uma credencial da API). Esse adaptador foi testado só com um cliente simulado; os resultados acima são todos do modelo local.

```sh
pytest                        # 139 testes, sem internet
python -m evals.judge         # checagem de sentido
python -m evals.build_questions && python -m evals.retrieval
python -m evals.agent         # 20 jogos e 20 ataques
```

### Limites

- Os pesos da nota são uma hipótese inicial. Ainda precisam ser comparados com a avaliação de quem trabalha com marketing de jogos.
- As cenas são sugestões. A frase sustenta a ideia, não cada detalhe de câmera.
- Os jogos parecidos são achados pelas etiquetas da loja, e algumas combinações são fracas.
- As páginas da loja não têm contrato oficial e podem mudar. Os membros do hub são só uma aproximação do interesse.
- Só são publicadas aqui frases curtas com link. Nenhum perfil de jogador é guardado.

### Estrutura do projeto

```
src/game_growth/   steam, storage, scoring, documents, retrieval, llm, agent, report, i18n, mcp_server, cli
evals/             perguntas, pares rotulados, ataques, scripts e resultados
tests/             139 testes, rodados no GitHub Actions em Python 3.11 e 3.13
app.py             demo com 8 relatórios escolhidos da rodada final
```

### Tecnologias

Python, agentes de IA, tool use / function calling, RAG, busca híbrida, BM25, embeddings, FastEmbed, ONNX, Reciprocal Rank Fusion, LLM, Ollama, Qwen3, API do Claude (Anthropic, opcional), saídas estruturadas, Pydantic, MCP (Model Context Protocol), avaliação de LLM (Recall@k, MRR, LLM como avaliador), defesa contra prompt injection, aprovação humana, dados da Steam, web scraping, httpx, BeautifulSoup, SQLite, Streamlit, pytest, Ruff, GitHub Actions (CI).
