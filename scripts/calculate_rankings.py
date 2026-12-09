#!/usr/bin/env python3

import csv
from collections import defaultdict

TEAMS_FILE = "girls_basketball_alignment_2026_2027.csv"
GAMES_FILE = "data/games.csv"
OUTPUT_FILE = "data/rankings.csv"

DIVISION_ORDER = {
    "IV": 1,
    "III": 2,
    "II": 3,
    "I": 4
}


def load_teams():
    teams = {}

    with open(TEAMS_FILE, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row in reader:
            teams[row["School"]] = {
                "division": row["Division"],
                "type": row["Type"]
            }

    return teams


def load_games():
    games = []

    with open(GAMES_FILE, encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row in reader:
            games.append(row)

    return games


def calculate_records(games):
    wins = defaultdict(int)
    losses = defaultdict(int)

    for game in games:

        team = game["team"]
        opponent = game["opponent"]

        team_score = int(game["team_score"])
        opponent_score = int(game["opponent_score"])

        if team_score > opponent_score:
            wins[team] += 1
            losses[opponent] += 1
        else:
            wins[opponent] += 1
            losses[team] += 1

    return wins, losses


def winning_percentage(team, wins, losses):

    total_games = wins[team] + losses[team]

    if total_games == 0:
        return 0.0

    return wins[team] / total_games


def classification_bonus(team, opponent, teams):

    if team not in teams:
        return 0

    if opponent not in teams:
        return 0

    team_div = teams[team]["division"]
    opp_div = teams[opponent]["division"]

    if DIVISION_ORDER.get(opp_div, 0) > DIVISION_ORDER.get(team_div, 0):
        return 2

    return 0


def calculate_rankings():

    teams = load_teams()
    games = load_games()

    wins, losses = calculate_records(games)

    power_points = defaultdict(float)
    games_played = defaultdict(int)

    for game in games:

        team = game["team"]
        opponent = game["opponent"]

        if team not in teams:
            continue

        if opponent not in teams:
            continue

        team_score = int(game["team_score"])
        opponent_score = int(game["opponent_score"])

        opponent_wp = winning_percentage(
            opponent,
            wins,
            losses
        )

        if team_score > opponent_score:

            points = (
                25
                + (opponent_wp * 30)
                + classification_bonus(team, opponent, teams)
            )

        else:

            points = opponent_wp * 30

        power_points[team] += points
        games_played[team] += 1

    rankings = []

    for team in power_points:

        gp = games_played[team]

        if gp == 0:
            continue

        rating = round(
            power_points[team] / gp,
            2
        )

        rankings.append({
            "team": team,
            "games_played": gp,
            "power_points": round(
                power_points[team],
                2
            ),
            "rating": rating
        })

    rankings.sort(
        key=lambda x: x["rating"],
        reverse=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        newline="",
        encoding="utf-8"
    ) as f:

        writer = csv.DictWriter(
            f,
            fieldnames=[
                "rank",
                "team",
                "games_played",
                "power_points",
                "rating"
            ]
        )

        writer.writeheader()

        for rank, row in enumerate(rankings, start=1):

            writer.writerow({
                "rank": rank,
                "team": row["team"],
                "games_played": row["games_played"],
                "power_points": row["power_points"],
                "rating": row["rating"]
            })

    print(f"Created {OUTPUT_FILE}")
    print(f"Ranked {len(rankings)} teams")


if __name__ == "__main__":
    calculate_rankings()
