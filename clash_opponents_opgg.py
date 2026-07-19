from typing import Tuple

import requests, urllib3
import sys
import json
import pyperclip
from urllib.parse import quote
urllib3.disable_warnings()


def _make_session(verify: bool, auth: Tuple[str, str]) -> requests.Session:
    s = requests.Session()
    s.verify = verify
    s.auth = auth  # BasicAuth tuple
    s.headers.update({
        "Accept": "application/json",
        "User-Agent": f"lcu_dumper/2",
    })
    return s


lockfile_path = r"D:\Riot Games\League of Legends\lockfile"

try:
    with open(lockfile_path, "r") as f:
        contents = f.read()
except:
    print("Wrong path or league is not open")
    sys.exit()

name, pid, port, token, protocol = contents.split(":")
session = _make_session(False, auth=("riot", token))
base_url = f'https://127.0.0.1:{port}'

tournaments = session.get(f'{base_url}/lol-clash/v1/currentTournamentIds')
tournament_ids = tournaments.json()

if not tournament_ids:
    print("No active Clash tournaments found")
    sys.exit()

tournament_id = tournament_ids[0]
tournament_data = session.get(f'{base_url}/lol-clash/v1/tournament/{tournament_id}/player').json()
roster_id = tournament_data['rosterId']
bracket_id = tournament_data['bracketId']

print(f"roster_id={roster_id!r} ({type(roster_id).__name__}) bracket_id={bracket_id!r}")

if bracket_id != -1:
    bracket = session.get(f'{base_url}/lol-clash/v1/bracket/{bracket_id}')
    bracket_matches = bracket.json()['matches']

    opponenent_roster_id = -1
    for bracket_match in bracket_matches:
        r1 = bracket_match['rosterId1']
        r2 = bracket_match['rosterId2']

        # Normalize to int in case of any str/int mismatch from the API
        if int(r1) == int(roster_id):
            opponenent_roster_id = r2
            print(f"Matched on rosterId1 in match {bracket_match['id']} (status={bracket_match['status']})")
            break
        elif int(r2) == int(roster_id):
            opponenent_roster_id = r1
            print(f"Matched on rosterId2 in match {bracket_match['id']} (status={bracket_match['status']})")
            break

    if opponenent_roster_id != -1 and opponenent_roster_id > 0:
        roster = session.get(f'{base_url}/lol-clash/v1/roster/{opponenent_roster_id}').json()
        members = roster['members']
        result = ''
        for member in members:
            summonerId = member['summonerId']

            summoner = session.get(f'{base_url}/lol-summoner/v1/summoners/{summonerId}').json()
            name = summoner['gameName']
            tag = summoner['tagLine']
            base_opgg = "https://op.gg/lol/summoners/ru"

            encoded_name = quote(name)  # spaces -> %20, handles other special chars too
            url = f'{base_opgg}/{encoded_name}-{tag}'
            display_text = f'{name}#{tag}'

            result += f'{display_text} - {url}\n'

        pyperclip.copy(result)
        print("Copied to clipboard")
        print(result)
    elif opponenent_roster_id < 0:
        print(f"Opponent not decided yet (placeholder roster id {opponenent_roster_id}) — bracket slot pending a prior match's result")
    else:
        print("couldn't find an opponent roster id — dumping all matches for debugging:")
        for m in bracket_matches:
            print(m)
else:
    print("bracket is not formed yet")