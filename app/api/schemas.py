from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Request(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    match_id: int = Field(gt=0, description="ID da partida no StatsBomb", examples=[3869685])


class MatchSummaryRequest(Request):
    pass


class PlayerProfileRequest(Request):
    player_name: str = Field(min_length=2, max_length=80, description="Nome ou apelido do jogador",
                             examples=["Lionel Messi"])
    include_analysis: bool = Field(default=True, description="Gera a análise do jogador com o LLM")


class NarrationStyle(str, Enum):
    formal = "formal"
    humoristico = "humoristico"
    tecnico = "tecnico"


class MatchNarrationRequest(Request):
    style: NarrationStyle = Field(description="Estilo da narração", examples=["formal"])


class MainEvent(BaseModel):
    periodo: str
    minuto: str
    tipo: str
    time: str
    jogador: str | None = None
    assistencia: str | None = None
    detalhe: str = ""


class MatchInfo(BaseModel):
    match_id: int
    time_mandante: str
    time_visitante: str
    placar: str
    placar_penaltis: str | None = None
    vencedor: str


class MatchSummaryResponse(MatchInfo):
    eventos_principais: list[MainEvent]
    sumarizacao: str = Field(min_length=1)


class MatchNarrationResponse(MatchInfo):
    estilo: NarrationStyle
    narracao: str = Field(min_length=1)


class PlayerStats(BaseModel):
    minutos_jogados: int = Field(ge=0, description="Inclui os acréscimos")
    passes: int = Field(ge=0)
    passes_completos: int = Field(ge=0)
    precisao_passes_pct: float = Field(ge=0, le=100)
    passes_para_finalizacao: int = Field(ge=0)
    finalizacoes: int = Field(ge=0)
    finalizacoes_no_gol: int = Field(ge=0)
    gols: int = Field(ge=0)
    assistencias: int = Field(ge=0)
    xg: float = Field(ge=0)
    desarmes: int = Field(ge=0)
    interceptacoes: int = Field(ge=0)
    recuperacoes: int = Field(ge=0)
    dribles_certos: int = Field(ge=0)
    faltas_cometidas: int = Field(ge=0)
    faltas_sofridas: int = Field(ge=0)
    cartoes_amarelos: int = Field(ge=0)
    cartoes_vermelhos: int = Field(ge=0)


class PlayerProfileResponse(BaseModel):
    match_id: int
    nome: str
    nome_completo: str
    time: str
    camisa: int
    posicao: str | None = None
    estatisticas: PlayerStats
    analise: str | None = None
    aviso: str | None = None


class ErrorResponse(BaseModel):
    detail: str
