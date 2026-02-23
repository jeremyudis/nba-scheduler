#!/usr/bin/env python3
from __future__ import annotations

from nba_scheduler.constants import INCLUDED_SEASONS
from nba_scheduler.real_data import generate_all_real_data


if __name__ == "__main__":
    generate_all_real_data(force=True, seasons=INCLUDED_SEASONS)
    print("Fetched real NBA schedules for seasons:", INCLUDED_SEASONS)
