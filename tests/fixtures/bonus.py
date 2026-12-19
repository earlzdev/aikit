"""Disposable product for the stale approval walk. One JSON event per command."""
import argparse
import json

parser = argparse.ArgumentParser()
parser.add_argument("--double-credit", action="store_true")
parser.add_argument("--single-parent", action="store_true")
args = parser.parse_args()
balance = 5
pending = True
parents = {"A": None} if args.single_parent else {"A": None, "B": None}
while True:
    try:
        action, actor = input().split()
    except EOFError:
        break
    if actor == "child" and action == "balance":
        print(json.dumps({"minutes": balance}))
        continue
    if actor not in parents:
        print(json.dumps({"error": "parent unavailable"}))
        continue
    if action == "open":
        parents[actor] = "Pending" if pending else "Approved"
    elif action == "approve" and parents[actor] == "Pending":
        if pending or args.double_credit:
            balance += 15
        pending = False
        parents[actor] = "Approved"
    print(json.dumps({"parent": actor, "status": parents[actor]}))
