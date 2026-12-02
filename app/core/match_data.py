import warnings
from functools import lru_cache

import pandas as pd
import requests
from statsbombpy import sb
from statsbombpy.api_client import NoAuthWarning

from app.core.errors import DataSourceError, MatchNotFoundError

warnings.filterwarnings("ignore", category=NoAuthWarning)


def _fetch(function, match_id: int):
    try:
        return function(match_id=match_id)
    except requests.HTTPError as error:
        if error.response is not None and error.response.status_code == 404:
            raise MatchNotFoundError(f"Partida {match_id} não encontrada no StatsBomb.") from error
        raise DataSourceError("A API do StatsBomb retornou um erro.") from error
    except requests.RequestException as error:
        raise DataSourceError("Não foi possível acessar a API do StatsBomb.") from error


@lru_cache(maxsize=16)
def get_match_raw_data(match_id: int) -> pd.DataFrame:
    events = _fetch(sb.events, match_id)
    if events.empty:
        raise MatchNotFoundError(f"A partida {match_id} não tem eventos.")
    return events.sort_values("index").reset_index(drop=True)


@lru_cache(maxsize=16)
def get_match_lineups(match_id: int) -> dict:
    return _fetch(sb.lineups, match_id)
