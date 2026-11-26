"""Dados e dublês compartilhados pelos testes do chat (Groq simulada)."""

DOCS = [
    {"id": "projeto-aaa", "tipo": "projeto", "titulo": "Escola de Robótica Comunitária",
     "texto": "Projeto: Escola de Robótica Comunitária. Organização: Instituto Aprender Mais. Causa: Educação. "
              "Local: São Paulo/SP. ODS: ODS 4 - Educação de Qualidade. Oficinas gratuitas de robótica.",
     "metadados": {"link": "https://exemplo.org/robotica", "uf": "SP"}},
    {"id": "projeto-bbb", "tipo": "projeto", "titulo": "Horta Urbana Sustentável",
     "texto": "Projeto: Horta Urbana Sustentável. Organização: Associação Verde Vida. Causa: Meio Ambiente. "
              "Local: Curitiba/PR. ODS: ODS 2 - Fome Zero. Hortas comunitárias em áreas urbanas.",
     "metadados": {"link": "https://exemplo.org/horta", "uf": "PR"}},
    {"id": "noticia-ccc", "tipo": "noticia", "titulo": "ONU reúne empresas na agenda ESG",
     "texto": "ONU reúne empresas na agenda ESG. Fórum reuniu executivos em São Paulo.",
     "metadados": {"url": "https://exemplo.org/noticia"}},
]
STATS = {
    "total_projetos": 2, "total_noticias": 1, "n_causas": 2, "n_ufs": 2, "n_ods": 2,
    "projetos_por_causa": {"Educação": 1, "Meio Ambiente": 1},
    "projetos_por_uf": {"SP": 1, "PR": 1},
    "projetos_por_ods": {"ODS 4 - Educação de Qualidade": 1, "ODS 2 - Fome Zero": 1},
    "noticias_por_ods": {"ODS 17 - Parcerias": 1},
}


class RespostaFalsa:
    def __init__(self, status=200, texto="Resposta do modelo [projeto-aaa].", headers=None, corpo=None):
        self.status_code = status
        self.headers = headers or {}
        self._corpo = corpo if corpo is not None else {
            "model": "llama-teste", "choices": [{"message": {"content": texto}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
        }

    def json(self):
        if isinstance(self._corpo, Exception):
            raise self._corpo
        return self._corpo


class HttpFalso:
    """Registra as chamadas e devolve respostas programadas (a última se repete)."""

    def __init__(self, *respostas):
        self.respostas = list(respostas) or [RespostaFalsa()]
        self.chamadas = []

    def __call__(self, url, headers=None, json=None, timeout=None):
        self.chamadas.append({"url": url, "headers": headers, "json": json, "timeout": timeout})
        r = self.respostas.pop(0) if len(self.respostas) > 1 else self.respostas[0]
        if isinstance(r, Exception):
            raise r
        return r
