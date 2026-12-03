"""Definitive Edition Chapter 3 lab: the action inventory for a product that acts (Caldwell, illustrative).

python de_action_inventory.py         # lint the kickoff-deck design and the day-4 written answers
Inputs and provenance: data/de_ch03_inputs.json. Nothing here calls a model or touches a system.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "fieldkit"))
from fieldkit.first_week import Action, lint_actions, six_questions  # noqa: E402

D = json.load(open(os.path.join(HERE, "data", "de_ch03_inputs.json")))


def load(name):
    return [Action(**a) for a in D["actions"][name]]


if __name__ == "__main__":
    for name, label in (("v0_kickoff_deck", "v0: what the kickoff deck implied"),
                        ("v1_written_answers", "v1: the day-4 written answers of the replayed week")):
        acts = load(name); f = lint_actions(acts)
        print(f"== {label}: {len(acts)} actions, {len(f)} findings ==")
        for a, rule, why in f:
            print(f"  {a:<28} {rule:<12} {why}")
        if not f:
            print("  nothing for the architect to find")
        print()
    for name in ("v0_kickoff_deck", "v1_written_answers"):
        a = [x for x in load(name) if x.name == "create claim"][0]
        print(f"six questions, 'create claim', {name.split('_')[0]}:")
        for q, ans in six_questions(a):
            print(f"  {q:<33} {ans}")
        print()
