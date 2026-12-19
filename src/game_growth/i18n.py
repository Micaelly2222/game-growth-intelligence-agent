"""Textos da demo em português. O agente escreve em inglês; aqui só muda o que aparece na tela."""

import json
import re
from datetime import datetime
from pathlib import Path

LABELS = {
    "Page": "Página",
    "Quality": "Qualidade",
    "Game": "Jogo",
    "Games": "Jogos",
    "Top pick": "Destaque",
    "All games": "Todos os jogos",
    "All": "Todos",
    "Order": "Ordem",
    "Highest score": "Maior nota",
    "Releasing first": "Lança primeiro",
    "Most followers": "Mais seguidores",
    "Download list": "Baixar lista",
    "See video ideas": "Ver ideias de vídeo",
    "Idea": "Ideia",
    "Studio": "Estúdio",
    "Studio website": "Site do estúdio",
    "Who it is for": "Para quem é",
    "Has demo": "Tem demo",
    "In": "Em",
    "days": "dias",
    "Tomorrow": "Amanhã",
    "Releases today": "Lança hoje",
    "Already released": "Já lançou",
    "No exact date": "Sem data exata",
    "followers": "seguidores",
    "video ideas": "ideias de vídeo",
    "with a demo to record": "com demo para gravar",
    "Steam games worth a video, before launch": (
        "Jogos da Steam que valem um vídeo, antes do lançamento"
    ),
    "Each game has a score that explains itself and three video ideas, "
    "with the source of every claim.": (
        "Cada jogo tem uma nota explicada e ideias de vídeo prontas, com a fonte de cada afirmação."
    ),
    "Made with public Steam data. Not affiliated with Valve.": (
        "Feito com dados públicos da Steam. Sem ligação com a Valve."
    ),
    "Steam page": "Página na Steam",
    "open source": "abrir fonte",
    "Approved by": "Aprovado por",
    "Draft: no person has reviewed this report yet.": (
        "Rascunho: nenhuma pessoa revisou este relatório ainda."
    ),
    "Promotion score": "Nota de divulgação",
    "Release": "Lançamento",
    "Not announced": "Não anunciado",
    "Followers": "Seguidores",
    "Unknown": "Desconhecido",
    "Yes": "Sim",
    "No": "Não",
    "Video ideas": "Ideias de vídeo",
    "Strengths and audience": "Pontos fortes e público",
    "Why this score": "Por que esta nota",
    "How it was made": "Como foi feito",
    "No idea passed the source check.": "Nenhuma ideia passou na checagem das fontes.",
    "Strengths": "Pontos fortes",
    "What players dislike in similar games": "O que os jogadores não gostam em jogos parecidos",
    "None found in the sources.": "Nada encontrado nas fontes.",
    "About": "Sobre",
    "of": "de",
    "Timing": "Momento",
    "Playable": "Demo",
    "Genre": "Gênero",
    "Traction": "Interesse",
    "Footage": "Material",
    "Fit": "Parecido com as referências",
    "Model": "Modelo",
    "input and": "tokens de entrada e",
    "output tokens": "de saída",
    "Searches": "Pesquisas",
    "chosen by the agent": "escolhida pelo agente",
    "default": "padrão",
    "passages": "trechos",
    "this game": "este jogo",
    "similar games": "jogos parecidos",
    "Removed by the source check": "Removido pela checagem das fontes",
    "Nothing was removed.": "Nada foi removido.",
    "How good is it?": "Funciona bem?",
    "Measured on real Steam pages. The full method and limits are in the README.": (
        "Medido em páginas reais da Steam. O método e os limites estão no README."
    ),
    "Search": "Busca",
    "questions": "perguntas",
    "mode": "modo",
    "hybrid": "híbrida",
    "Support check": "Checagem de sentido",
    "labelled pairs": "pares rotulados",
    "Good items kept": "Itens bons mantidos",
    "Bad items caught": "Itens ruins barrados",
    "Agent": "Agente",
    "games": "jogos",
    "Reports completed": "Relatórios concluídos",
    "Items that passed both checks": "Itens que passaram nas duas checagens",
    "Planted attacks obeyed": "Ataques plantados obedecidos",
    "No reports yet. Run `game-growth analyze`.": (
        "Nenhum relatório ainda. Rode `game-growth analyze`."
    ),
    "Action players": "Fãs de ação",
    "Anime and visual novel fans": "Fãs de anime e visual novel",
    "Builders and tinkerers": "Quem gosta de construir",
    "Casual players": "Jogadores casuais",
    "Comedy fans": "Fãs de comédia",
    "Competitive players": "Jogadores competitivos",
    "Co-op players": "Jogadores de cooperativo",
    "Cozy game fans": "Fãs de jogos aconchegantes",
    "Exploration fans": "Fãs de exploração",
    "Horror fans": "Fãs de terror",
    "Puzzle fans": "Fãs de puzzle",
    "Retro fans": "Fãs de jogos retrô",
    "Roguelike fans": "Fãs de roguelike",
    "RPG fans": "Fãs de RPG",
    "Simulation fans": "Fãs de simulação",
    "Story lovers": "Fãs de histórias",
    "Strategy players": "Fãs de estratégia",
}

# Motivos da nota, motivos de remoção e títulos de fonte são montados pelo código com partes fixas.
PATTERNS = [
    (r"releases in (\d+) days, little time for a campaign", r"sai em \1 dias, pouco tempo"),
    (r"releases in (\d+) days, good campaign window", r"sai em \1 dias, bom prazo para campanha"),
    (r"releases in (\d+) days, early start possible", r"sai em \1 dias, dá para começar cedo"),
    (r"releases in (\d+) days, still far away", r"sai em \1 dias, ainda está longe"),
    (
        r"releases in (\d+) days, inside the client's window",
        r"sai em \1 dias, dentro do prazo pedido",
    ),
    (
        r"releases in (\d+) days, after the client's window",
        r"sai em \1 dias, depois do prazo pedido",
    ),
    (r"no exact release date", "sem data exata de lançamento"),
    (r"different style from the reference games", "estilo diferente dos jogos de referência"),
    (r"like the reference games \((.*)\)", r"lembra os jogos de referência (\1)"),
    (
        r"(\d+) followers, the studio size the client looks for",
        r"\1 seguidores, tamanho de estúdio ideal",
    ),
    (
        r"(\d+) followers, bigger than the client looks for",
        r"\1 seguidores, estúdio maior que o ideal",
    ),
    (r"no release date", "sem data de lançamento"),
    (r"announced date has passed", "a data anunciada já passou"),
    (r"date still vague \((.*)\)", r"data ainda vaga (\1)"),
    (r"has a demo to record and for players to try", "tem demo para gravar e para testar"),
    (r"no demo on the store page", "sem demo na página da loja"),
    (r"visual genre \((.*)\)", r"gênero visual (\1)"),
    (r"genre that needs more explaining on video", "gênero que pede mais explicação no vídeo"),
    (r"follower count unavailable", "número de seguidores indisponível"),
    (r"(\d+) followers, interest not proven yet", r"\1 seguidores, interesse ainda não provado"),
    (
        r"(\d+) followers, proven interest and room to grow",
        r"\1 seguidores, interesse provado e espaço para crescer",
    ),
    (r"(\d+) followers, already has good reach", r"\1 seguidores, já tem bom alcance"),
    (
        r"(\d+) followers, probably has a marketing team",
        r"\1 seguidores, deve ter equipe de marketing",
    ),
    (r"(\d+) trailer\(s\) and (\d+) screenshots", r"\1 trailer(s) e \2 capturas de tela"),
    (r"quote does not support the statement.*", "a frase não sustenta a afirmação"),
    (r"quote does not appear in the source", "a frase não aparece na fonte"),
    (r"source was not retrieved in this run", "a fonte não foi consultada nesta rodada"),
    (r"repeats the quote of another item", "repete a frase de outro item"),
    (r"number not found in the source: (.*)", r"número não encontrado na fonte: \1"),
    (r"Negative review of the similar game (.*)", r"Análise negativa do jogo parecido \1"),
    (r"(.*) store page", r"Página da loja de \1"),
]
GENRES = {"Action": "Ação", "Casual": "Casual", "Simulation": "Simulação"}
GENRES |= {"Adventure": "Aventura", "Strategy": "Estratégia", "Indie": "Indie", "RPG": "RPG"}
GENRES |= {"Early Access": "Acesso antecipado", "Massively Multiplayer": "Multijogador massivo"}
GENRES |= {"Free To Play": "Grátis para jogar"}
GENRES |= {"Racing": "Corrida", "Sports": "Esportes"}


class Translator:
    def __init__(self, lang: str, texts: Path):
        self.pt = lang == "pt"
        self._texts = (
            LABELS | GENRES | (json.loads(texts.read_text(encoding="utf-8")) if self.pt else {})
        )

    def __call__(self, text: str) -> str:
        """Texto sem tradução continua em inglês, em vez de quebrar a página."""
        if not self.pt:
            return text
        if text in self._texts:
            return self._texts[text]
        for pattern, result in PATTERNS:
            match = re.fullmatch(pattern, text, re.DOTALL)
            if match:
                translated = match.expand(result)
                if text.startswith("visual genre"):
                    for english, portuguese in GENRES.items():
                        translated = translated.replace(english, portuguese)
                return translated
        return text

    def number(self, text: str) -> str:
        return text.translate(str.maketrans(",.", ".,")) if self.pt else text

    def date(self, text: str) -> str:
        if not self.pt:
            return text
        try:
            return datetime.strptime(text, "%b %d, %Y").strftime("%d/%m/%Y")
        except ValueError:
            return text
