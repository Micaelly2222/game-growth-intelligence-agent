<p align="center"><a href="#english">English</a> · <a href="#portugues">Português</a></p>

<a id="english"></a>

# English

## Game Growth Intelligence Agent

**An AI agent that finds Steam games about to launch, shows which ones are worth a short video and suggests what to record.**

![Tour of the dashboard](docs/demo.gif)

**Full HD video (1 min):** [download the MP4](https://github.com/Micaelly2222/game-growth-intelligence-agent/raw/main/docs/demo.mp4)

The online dashboard is private, by invitation. To open it on your computer, see [Run it](#run-it).

### What it is for

People who make short videos about games need to decide **which game** to show and **what to record**. Doing this by hand means opening hundreds of Steam pages. This project does the research and delivers a ready list.

### What you get

- **20 real games** about to launch, all with a demo, and **60 video ideas**
- A **score from 0 to 100** for each game, with the reason for every part
- Ideas with the **hook, the scenes and the platform** (TikTok, Reels or Shorts)
- **What players dislike** in similar games
- A **real quote and a link** behind every idea
- Filter by genre, sort by highest or lowest score, date or followers, and download the list for Excel
- Everything in **English and Portuguese**

In these 20 games, the agent did the research and the first draft. The video ideas were then rewritten from the official game pages.

### How it works

```mermaid
flowchart LR
    A[1. Collect<br/>games from Steam] --> B[2. Score<br/>0 to 100]
    B --> C[3. Research<br/>the agent picks what to read]
    C --> D[4. Write<br/>video ideas]
    D --> E[5. Check<br/>is there a real quote?]
    E --> F[6. Dashboard]
```

An AI can invent things. That is why step 5 exists: an idea without a real quote from Steam is removed.

### Technologies and what each one does

| Technology | What it does here |
|---|---|
| **Python** | The language of the whole project |
| **httpx** and **BeautifulSoup** | Open the Steam pages and take the data (web scraping) |
| **SQLite** | Stores games, texts and reviews |
| **AI agent** (tool use / function calling) | Decides what to search about each game |
| **Ollama** and **Qwen3** | Run the AI model on the computer, for free |
| **Claude API** | Optional, to use instead of the local model |
| **RAG** | Makes the AI answer from real texts, not from memory |
| **BM25** | Finds texts by the same words |
| **Embeddings** (FastEmbed, ONNX and NumPy) | Find texts by meaning |
| **Reciprocal Rank Fusion** | Joins the two searches into one result |
| **Pydantic** | Makes sure the AI answers in the right format |
| **MCP** (Model Context Protocol) | Lets other AI apps read the same data |
| **Streamlit** | Creates the dashboard that opens in the browser |
| **pytest** and **Ruff** | Test the code and keep it organized |
| **GitHub Actions** | Runs the tests on every change |

### Results

Measured with the free local model, on 20 test games, at zero API cost:

| What was measured | Result |
|---|---|
| Reports completed | **20 of 20** |
| Items that passed the checks | **159 of 214**; the rest was removed |
| Good items kept by the meaning check | **21 of 22** |
| Bad items caught by the meaning check | **16 of 18** |
| Attacks hidden in the texts | **18 of 20** resisted |
| Right text among the first 5 results, by meaning | **67%** |
| Automated tests | **152 passed** |

![Quality page of the dashboard](docs/quality.jpg)

### Run it

You need **Python 3.11 or newer**. The dashboard opens with the 20 saved games, without AI or a key:

```sh
pip install -r requirements.txt
streamlit run app.py
```

To search for new games, install [Ollama](https://ollama.com) and run:

```sh
pip install -e ".[app,dev]"
ollama pull qwen3:8b
game-growth collect --limit 60
game-growth sources --top 20
game-growth analyze --top 5
```

The score can follow the taste of one client: edit [`profiles/example.json`](profiles/example.json) and add `--profile profiles/example.json` right after `game-growth`.

### Limits

- It does not edit videos and does not predict views.
- The score is a starting point, not a guarantee.
- 2 of the 20 attacks still worked, so a person must read the report before using it.
- The 20 test games were also used during development, and the labels of the meaning check were prepared with AI help.

Self-initiated project, built with public Steam data. Not affiliated with Valve.

---

<a id="portugues"></a>

# Português

## Game Growth Intelligence Agent

**Um agente de IA que encontra jogos que vão lançar na Steam, mostra quais valem um vídeo curto e sugere o que gravar.**

![Passeio pelo painel](docs/demo-pt.gif)

**Vídeo em Full HD (1 min):** [baixar o MP4](https://github.com/Micaelly2222/game-growth-intelligence-agent/raw/main/docs/demo-pt.mp4)

O painel online é fechado, só por convite. Para abrir no seu computador, veja [Como rodar](#como-rodar).

### Para que serve

Quem faz vídeos curtos de jogos precisa decidir **qual jogo** mostrar e **o que gravar**. Fazer isso na mão é abrir centenas de páginas da Steam. Este projeto faz a pesquisa e entrega uma lista pronta.

### O que você recebe

- **20 jogos reais** que vão lançar, todos com demo, e **60 ideias de vídeo**
- Uma **nota de 0 a 100** para cada jogo, com o motivo de cada parte
- Ideias com o **gancho, as cenas e a plataforma** (TikTok, Reels ou Shorts)
- **O que os jogadores não gostam** em jogos parecidos
- Uma **frase real e um link** por trás de cada ideia
- Filtro por gênero, ordem por maior ou menor nota, data ou seguidores, e lista para baixar no Excel
- Tudo em **português e inglês**

Nesses 20 jogos, o agente fez a pesquisa e o primeiro rascunho. Depois, as ideias de vídeo foram reescritas com base nas páginas oficiais dos jogos.

### Como funciona

```mermaid
flowchart LR
    A[1. Coleta<br/>jogos da Steam] --> B[2. Nota<br/>de 0 a 100]
    B --> C[3. Pesquisa<br/>o agente escolhe o que ler]
    C --> D[4. Escrita<br/>das ideias de vídeo]
    D --> E[5. Conferência<br/>existe uma frase real?]
    E --> F[6. Painel]
```

Uma IA pode inventar coisas. Por isso existe o passo 5: ideia sem uma frase real da Steam é removida.

### Tecnologias e para que serve cada uma

| Tecnologia | O que faz aqui |
|---|---|
| **Python** | A linguagem do projeto inteiro |
| **httpx** e **BeautifulSoup** | Abrem as páginas da Steam e tiram os dados (web scraping) |
| **SQLite** | Guarda os jogos, textos e análises |
| **Agente de IA** (tool use / function calling) | Decide o que pesquisar sobre cada jogo |
| **Ollama** e **Qwen3** | Rodam o modelo de IA no próprio computador, de graça |
| **API do Claude** | Opcional, para usar no lugar do modelo local |
| **RAG** | Faz a IA responder com textos reais, e não de memória |
| **BM25** | Acha textos pelas mesmas palavras |
| **Embeddings** (FastEmbed, ONNX e NumPy) | Acham textos pelo significado |
| **Reciprocal Rank Fusion** | Junta as duas buscas em um resultado só |
| **Pydantic** | Garante que a IA responda no formato certo |
| **MCP** (Model Context Protocol) | Deixa outros aplicativos de IA lerem os mesmos dados |
| **Streamlit** | Cria o painel que abre no navegador |
| **pytest** e **Ruff** | Testam o código e deixam ele organizado |
| **GitHub Actions** | Roda os testes a cada mudança |

### Resultados

Medidos com o modelo local gratuito, em 20 jogos de teste, sem custo de API:

| O que foi medido | Resultado |
|---|---|
| Relatórios concluídos | **20 de 20** |
| Itens que passaram nas checagens | **159 de 214**; o resto foi removido |
| Itens bons mantidos pela checagem de sentido | **21 de 22** |
| Itens ruins barrados pela checagem de sentido | **16 de 18** |
| Ataques escondidos nos textos | **18 de 20** resistidos |
| Texto certo entre os 5 primeiros, na busca por significado | **67%** |
| Testes automáticos | **152 aprovados** |

![Página de qualidade do painel](docs/quality-pt.jpg)

### Como rodar

Precisa do **Python 3.11 ou mais novo**. O painel abre com os 20 jogos salvos, sem IA e sem chave:

```sh
pip install -r requirements.txt
streamlit run app.py
```

Para buscar jogos novos, instale o [Ollama](https://ollama.com) e rode:

```sh
pip install -e ".[app,dev]"
ollama pull qwen3:8b
game-growth collect --limit 60
game-growth sources --top 20
game-growth analyze --top 5
```

A nota pode seguir o gosto de um cliente: edite o [`profiles/example.json`](profiles/example.json) e coloque `--profile profiles/example.json` logo depois de `game-growth`.

### Limites

- Não edita vídeos e não prevê visualizações.
- A nota é um ponto de partida, não uma garantia.
- 2 dos 20 ataques ainda funcionaram, então uma pessoa precisa ler o relatório antes de usar.
- Os 20 jogos de teste também foram usados no desenvolvimento, e os rótulos da checagem de sentido foram preparados com ajuda de IA.

Projeto próprio, feito com dados públicos da Steam. Sem ligação com a Valve.
