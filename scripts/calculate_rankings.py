#!/usr/bin/env python3
"""Calculate Louisiana girls basketball power ratings from season game results.

Place girls_basketball_master_corrected.csv in repository root, alongside data/games.csv.
Class B/C bonus treatment is provisional: no classification bonus is applied
for cross-group games involving B/C until the rule is verified.
"""
import csv
import re
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

TEAMS_FILE = Path('girls_basketball_master_corrected.csv')
GAMES_FILE = Path('data/games.csv')
OUTPUT_FILE = Path('data/rankings.csv')
UNMATCHED_FILE = Path('data/unmatched_teams.csv')
DIVISION_ORDER = {'IV': 1, 'III': 2, 'II': 3, 'I': 4}
# Keep this mapping limited to verified name equivalences.
ALIASES = {
    # 'LHSAA results name': 'Master CSV name',
}
OUT_OF_STATE = re.compile(r'\s-\s(?:TX|MS|AL|AR|OK|FL|GA|TN)\s-\s', re.I)


def normalized(name):
    return ' '.join(name.strip().split()).casefold()


def load_teams():
    with TEAMS_FILE.open(newline='', encoding='utf-8-sig') as file:
        rows = list(csv.DictReader(file))
    teams = {}
    for row in rows:
        name = row['School'].strip()
        key = normalized(name)
        if key in teams:
            raise ValueError(f'Duplicate school in master CSV: {name}')
        teams[key] = {'name': name, 'division': row['Division'].strip(),
                      'type': row['Type'].strip()}
    return teams


def canonical(name, teams):
    key = normalized(ALIASES.get(name.strip(), name))
    return teams[key]['name'] if key in teams else None


def load_games(teams):
    accepted = []
    seen = set()
    unmatched = defaultdict(int)
    out_of_state = 0
    duplicates = 0
    with GAMES_FILE.open(newline='', encoding='utf-8-sig') as file:
        for row in csv.DictReader(file):
            raw_a, raw_b = row['team'].strip(), row['opponent'].strip()
            if OUT_OF_STATE.search(raw_a) or OUT_OF_STATE.search(raw_b):
                out_of_state += 1
                continue
            a, b = canonical(raw_a, teams), canonical(raw_b, teams)
            if not a or not b:
                if not a: unmatched[raw_a] += 1
                if not b: unmatched[raw_b] += 1
                continue
            if a == b:
                continue
            try:
                score_a, score_b = int(row['team_score']), int(row['opponent_score'])
            except (ValueError, TypeError):
                continue
            if score_a == score_b:
                continue
            date = row['date'].strip()
            # The site may list each game from both teams' perspectives.
            key = (date, tuple(sorted(((a, score_a), (b, score_b)))))
            if key in seen:
                duplicates += 1
                continue
            seen.add(key)
            accepted.append((a, b, score_a, score_b))
    return accepted, unmatched, out_of_state, duplicates


def classification_bonus(team, opponent, teams):
    a = teams[normalized(team)]['division']
    b = teams[normalized(opponent)]['division']
    # Retain the prior script's +2 higher-division rule for I-IV only.
    # B/C cross-group adjustments require official-rule verification.
    if a in DIVISION_ORDER and b in DIVISION_ORDER:
        return 2 if DIVISION_ORDER[b] > DIVISION_ORDER[a] else 0
    return 0


def rounded(value):
    return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def calculate_rankings():
    teams = load_teams()
    games, unmatched, out_of_state, duplicates = load_games(teams)
    wins, losses = defaultdict(int), defaultdict(int)
    for a, b, sa, sb in games:
        winner, loser = (a, b) if sa > sb else (b, a)
        wins[winner] += 1
        losses[loser] += 1

    def win_pct(name):
        total = wins[name] + losses[name]
        return wins[name] / total if total else 0.0

    points = defaultdict(float)
    played = defaultdict(int)
    for a, b, sa, sb in games:
        for team, opponent, won in ((a, b, sa > sb), (b, a, sb > sa)):
            value = 30 * win_pct(opponent)
            if won:
                value += 25
            value += classification_bonus(team, opponent, teams)
            points[team] += value
            played[team] += 1

    rankings = []
    for name in played:
        entry = teams[normalized(name)]
        if entry["division"] not in DIVISION_ORDER:
            continue  # B/C affect opponent records but are not ranked.
        rankings.append({
            'team': name, 'division': entry['division'], 'type': entry['type'],
            'wins': wins[name], 'losses': losses[name],
            'games_played': played[name], 'power_points': rounded(points[name]),
            'rating': rounded(points[name] / played[name]),
        })
    # Rank only Divisions I-IV, separated by Select/Non-Select.
    groups = defaultdict(list)
    for row in rankings:
        groups[(row['division'], row['type'])].append(row)
    output = []
    for group in sorted(groups):
        members = sorted(groups[group], key=lambda r: (-r['rating'], r['team']))
        for rank, row in enumerate(members, 1):
            output.append({'rank': rank, **row})

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    fields = ['rank', 'team', 'division', 'type', 'wins', 'losses',
              'games_played', 'power_points', 'rating']
    with OUTPUT_FILE.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(output)
    with UNMATCHED_FILE.open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['school_name', 'appearances_in_excluded_games'])
        writer.writerows(sorted(unmatched.items(), key=lambda x: (-x[1], x[0])))
    print(f'Loaded {len(teams)} master schools; counted {len(games)} unique eligible games.')
    print(f'Skipped {out_of_state} explicitly labeled out-of-state rows and {duplicates} duplicates.')
    print(f'Ranked {len(output)} schools; {len(unmatched)} unmatched names logged to {UNMATCHED_FILE}.')
    print('NOTE: Classification bonuses involving B/C are not applied; verify rules before treating ratings as official.')


if __name__ == '__main__':
    calculate_rankings()
