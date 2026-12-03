from functools import cached_property

import pandas as pd

from app.core.match_data import get_match_lineups, get_match_raw_data

REGULAR_END = {1: 45, 2: 90, 3: 105, 4: 120}
PERIOD_START = {1: 0, 2: 45, 3: 90, 4: 105}
PERIOD_NAMES = {1: "1º tempo", 2: "2º tempo", 3: "1º tempo da prorrogação",
                4: "2º tempo da prorrogação", 5: "Disputa de pênaltis"}
SHOOTOUT = 5
EXTRA_TIME = 6

OPTIONAL_COLUMNS = [
    "player", "shot_outcome", "shot_type", "shot_statsbomb_xg", "shot_key_pass_id",
    "pass_outcome", "pass_goal_assist", "pass_shot_assist", "duel_type", "dribble_outcome",
    "foul_committed_card", "bad_behaviour_card", "substitution_replacement",
    "ball_recovery_recovery_failure",
]

CARD_NAMES = {"Yellow Card": "Cartão amarelo", "Second Yellow": "Segundo amarelo",
              "Red Card": "Cartão vermelho"}


class Match:
    def __init__(self, match_id: int):
        raw = get_match_raw_data(match_id)
        self.match_id = match_id
        self.events = raw.reindex(columns=list(dict.fromkeys([*raw.columns, *OPTIONAL_COLUMNS])))
        self.lineups = get_match_lineups(match_id)
        self.teams = self.events.loc[self.events["type"] == "Starting XI", "team"].tolist()[:2]
        self.display_names = {}
        for squad in self.lineups.values():
            for row in squad.itertuples():
                nickname = row.player_nickname
                self.display_names[row.player_name] = nickname if pd.notna(nickname) else row.player_name

    @cached_property
    def regular_events(self) -> pd.DataFrame:
        return self.events[self.events["period"] != SHOOTOUT]

    @cached_property
    def _events_by_player(self) -> dict:
        return dict(tuple(self.regular_events.groupby("player")))

    def player_events(self, player: str) -> pd.DataFrame:
        return self._events_by_player.get(player, self.regular_events.iloc[0:0])

    @cached_property
    def period_lengths(self) -> dict[int, int]:
        events = self.regular_events
        seconds = events["minute"] * 60 + events["second"]
        return {int(p): int(s.max()) - PERIOD_START[int(p)] * 60 for p, s in seconds.groupby(events["period"])}

    @cached_property
    def starters(self) -> set[str]:
        lineups = self.events.loc[self.events["type"] == "Starting XI", "tactics"]
        return {item["player"]["name"] for tactics in lineups for item in tactics["lineup"]}

    @cached_property
    def substitutions(self) -> pd.DataFrame:
        return self.regular_events[self.regular_events["type"] == "Substitution"]

    def name(self, player):
        return self.display_names.get(player, player) if pd.notna(player) else None

    def card_of(self, row):
        for card in (row["foul_committed_card"], row["bad_behaviour_card"]):
            if pd.notna(card):
                return card
        return None

    def periods(self) -> list[int]:
        return sorted(int(p) for p in self.events["period"].unique())

    def score(self) -> dict:
        goals = self._goals(self.events[self.events["period"] != SHOOTOUT])
        return {team: int((goals["team"] == team).sum()) for team in self.teams}

    def penalty_score(self) -> dict | None:
        shootout = self.events[self.events["period"] == SHOOTOUT]
        if shootout.empty:
            return None
        goals = self._goals(shootout)
        return {team: int((goals["team"] == team).sum()) for team in self.teams}

    @staticmethod
    def _goals(events: pd.DataFrame) -> pd.DataFrame:
        scored = (events["type"] == "Shot") & (events["shot_outcome"] == "Goal")
        return events[scored | (events["type"] == "Own Goal For")]

    def winner(self) -> str | None:
        for result in (self.score(), self.penalty_score()):
            if result:
                first, second = self.teams
                if result[first] != result[second]:
                    return max(result, key=result.get)
        return None


def period_numbers(period: int) -> tuple[int, ...]:
    return (3, 4) if period == EXTRA_TIME else (period,)


def minute_label(period: int, minute: int) -> str:
    if period == SHOOTOUT:
        return "pênaltis"
    end = REGULAR_END[period]
    return f"{end}+{minute - end + 1}'" if minute >= end else f"{minute + 1}'"


def load_match(match_id: int) -> Match:
    return Match(match_id)
