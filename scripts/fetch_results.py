#!/usr/bin/env python3

import csv
import re
import requests
from bs4 import BeautifulSoup

SEARCH_URL = "https://www.lhsaaonline.org/pr/bbpr/admin/ReportSchedule.asp?p=1&bb=2"

TARGET_DATE = "12/08/2026"

OUTPUT_FILE = "data/games.csv"


def parse_score(score_text):
    match = re.match(r"(\d+)-(\d+)", score_text.strip())

    if not match:
        return None

    return int(match.group(1)), int(match.group(2))


def fetch_results(date_string):

    payload = {
        "resultdate": date_string,
        "n": "",
        "h": "",
        "d": "",
        "f": "",
        "yr": "1"
    }

    response = requests.post(
        SEARCH_URL,
        data=payload,
        timeout=30
    )

    response.raise_for_status()

    return response.text


def extract_games(html):

    soup = BeautifulSoup(html, "html.parser")

    games = []
    seen = set()

    rows = soup.find_all("tr")

    for row in rows:

        cells = row.find_all("td")

        if len(cells) < 13:
            continue

        try:
            school = cells[1].get_text(" ", strip=True)
            game_date = cells[3].get_text(" ", strip=True)
            opponent = cells[4].get_text(" ", strip=True)
            score_text = cells[12].get_text(" ", strip=True)
        except Exception:
            continue

        if not score_text:
            continue

        score = parse_score(score_text)

        if not score:
            continue

        team_score, opponent_score = score

        game_key = (
            game_date.split()[0],
            tuple(sorted([school, opponent]))
        )

        if game_key in seen:
            continue

        seen.add(game_key)

        games.append({
            "date": game_date.split()[0],
            "team": school,
            "opponent": opponent,
            "team_score": team_score,
            "opponent_score": opponent_score
        })

    return games


def save_games(games):

    existing_games = []

    try:

        with open(
            OUTPUT_FILE,
            "r",
            encoding="utf-8"
        ) as f:

            reader = csv.DictReader(f)

            for row in reader:
                existing_games.append(row)

    except FileNotFoundError:
        pass

    game_keys = set()
    combined_games = []

    for game in existing_games:

        key = (
            game["date"],
            game["team"],
            game["opponent"]
        )

        game_keys.add(key)
        combined_games.append(game)

    for game in games:

        key = (
            game["date"],
            game["team"],
            game["opponent"]
        )

        if key not in game_keys:

            game_keys.add(key)
            combined_games.append(game)

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "date",
                "team",
                "opponent",
                "team_score",
                "opponent_score"
            ]
        )

        writer.writeheader()
        writer.writerows(combined_games)

    print(
        f"Saved {len(combined_games)} total games to {OUTPUT_FILE}"
    )

def main():

    print(f"Fetching {TARGET_DATE}...")

    html = fetch_results(TARGET_DATE)

    games = extract_games(html)

    print(f"Found {len(games)} completed games")

    save_games(games)

    print(f"Saved to {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
