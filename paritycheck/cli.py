import argparse, json
from .rules import load_rules
from .engine import compare
from .report import write_report

def main():
    parser = argparse.ArgumentParser(prog="paritycheck")
    commands = parser.add_subparsers(dest="command", required=True)
    cmd = commands.add_parser("compare")
    cmd.add_argument("--source", required=True)
    cmd.add_argument("--target", required=True)
    cmd.add_argument("--rules", required=True)
    cmd.add_argument("--out", required=True)
    args = parser.parse_args()
    result = compare(args.source, args.target, load_rules(args.rules))
    write_report(result, args.out)
    print(json.dumps(result, indent=2))
    raise SystemExit(1 if result["failed"] else 0)

if __name__ == "__main__":
    main()
