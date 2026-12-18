import zlib

import numpy as np

from game_growth.llm import Reply


class WordEmbedder:
    """Embedding de mentira e sem download: textos com palavras iguais ficam próximos."""

    def embed(self, texts):
        vectors = np.zeros((len(texts), 256), dtype=np.float32)
        for row, text in enumerate(texts):
            for word in text.lower().split():
                vectors[row, zlib.crc32(word.strip(".,").encode()) % 256] += 1
        return vectors


class ScriptedLLM:
    """Devolve respostas combinadas antes, uma fila por etapa do agente, e guarda o que recebeu."""

    name = "scripted"

    def __init__(self, research=(), strategy=(), complaints=(), judge=()):
        self.queues = {
            "research": list(research),
            "Strategy": list(strategy),
            "Complaints": list(complaints),
            "Judgement": list(judge),
        }
        self.seen = {step: [] for step in self.queues}

    def ask(self, conversation, tools=None, schema=None, retry=False):
        step = schema["title"] if schema else "research"
        self.seen[step].append(list(conversation.entries))
        if self.queues[step]:
            return self.queues[step].pop(0)
        return self._default(step, conversation)

    def _default(self, step, conversation):
        if step == "research":
            return Reply("DONE")
        if step == "Complaints":
            return Reply('{"audience_complaints": []}')
        if step == "Judgement":
            return Reply('{"reason": "", "supported": true}')
        raise AssertionError("o teste não previu esta chamada")
