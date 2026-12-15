#!/usr/bin/env python3

import csv
import re
from datetime import date, timedelta

import requests
from bs4 import BeautifulSoup

SEARCH_URL = "https://www.lhsaaonline.org/pr/bbpr/admin/ReportSchedule.asp?p=1&bb=2"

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
        if "Evans" in school or "Leesville" in school:
            print("DEBUG ROW")
            print([c.get_text(" ", strip=True) for c in cells])
        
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
        writer.writerows(games)

    print(
        f"Saved {len(games)} total games to {OUTPUT_FILE}"
    )


def main():

    start_date = date(2026, 10, 15)
    end_date = date.today()

    all_games = []
    current_date = start_date

    while current_date <= end_date:

        date_string = current_date.strftime("%m/%d/%Y")

        print(f"Fetching {date_string}...")

        try:

            html = fetch_results(date_string)

            games = extract_games(html)

            print(
                f"Found {len(games)} games for {date_string}"
            )

            all_games.extend(games)

        except Exception as e:

            print(
                f"Error fetching {date_string}: {e}"
            )

        current_date += timedelta(days=1)

    save_games(all_games)

    print(
        f"Finished. Saved {len(all_games)} total games."
    )


if __name__ == "__main__":
    main()
