"""Lib Manager CLI.

Tracks local filesystem paths to external SDKs/libraries (Android SDK,
ESP-IDF, etc.) in a single YAML file so other projects on the same
machine can look them up instead of hardcoding paths.
"""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

import yaml

SEED_ENTRIES = {
    "android_sdk": {
        "path": None,
        "description": "Android SDK root (contains platform-tools, build-tools, etc.)",
        "type": "sdk",
    },
    "esp32": {
        "path": None,
        "description": "ESP-IDF root directory (ESP32 development framework)",
        "type": "sdk",
    },
}


def get_config_path():
    home = os.environ.get("LIBMANAGER_HOME", str(Path.home() / ".libmanager"))
    return Path(home) / "libraries.yaml"


def load(config_path):
    if not config_path.exists():
        return {}
    with open(config_path) as f:
        data = yaml.safe_load(f)
    return data or {}


def save(config_path, data):
    config_path.parent.mkdir(parents=True, exist_ok=True)
    with open(config_path, "w") as f:
        yaml.safe_dump(data, f, sort_keys=True, default_flow_style=False)


def _parse_extra_fields(pairs):
    extra = {}
    for pair in pairs or []:
        if "=" not in pair:
            raise ValueError(f"Invalid field '{pair}', expected key=value")
        key, value = pair.split("=", 1)
        extra[key] = value
    return extra


def cmd_where(args, config_path):
    print(config_path)
    return 0


def cmd_init(args, config_path):
    if config_path.exists() and not args.force:
        print(f"{config_path} already exists. Use --force to overwrite.")
        return 1
    save(config_path, SEED_ENTRIES)
    print(f"Created {config_path} with seed entries: {', '.join(SEED_ENTRIES)}")
    return 0


def cmd_list(args, config_path):
    data = load(config_path)
    if not data:
        print("No entries yet. Run 'libmanager init' or 'libmanager add' to create some.")
        return 0
    for name in sorted(data):
        entry = data[name] or {}
        path = entry.get("path") or "(not set)"
        desc = entry.get("description", "")
        print(f"{name}: {path}")
        if desc:
            print(f"    {desc}")
    return 0


def cmd_get(args, config_path):
    data = load(config_path)
    entry = data.get(args.name)
    if entry is None:
        print(f"No entry named '{args.name}'.", file=sys.stderr)
        return 1
    field = args.field or "path"
    value = entry.get(field)
    if value is None:
        print(f"Field '{field}' not set on '{args.name}'.", file=sys.stderr)
        return 1
    print(value)
    return 0


def cmd_add(args, config_path):
    data = load(config_path)
    if args.name in data and not args.force:
        print(f"'{args.name}' already exists. Use --force to overwrite, or 'libmanager edit'.", file=sys.stderr)
        return 1
    entry = {
        "path": args.path,
        "description": args.description or "",
        "type": args.type or "sdk",
        "updated": str(date.today()),
    }
    entry.update(_parse_extra_fields(args.set))
    data[args.name] = entry
    save(config_path, data)
    print(f"Added '{args.name}' -> {args.path}")
    return 0


def cmd_edit(args, config_path):
    data = load(config_path)
    if args.name not in data:
        print(f"No entry named '{args.name}'. Use 'libmanager add' first.", file=sys.stderr)
        return 1
    entry = data[args.name] or {}
    if args.path is not None:
        entry["path"] = args.path
    if args.description is not None:
        entry["description"] = args.description
    if args.type is not None:
        entry["type"] = args.type
    entry.update(_parse_extra_fields(args.set))
    entry["updated"] = str(date.today())
    data[args.name] = entry
    save(config_path, data)
    print(f"Updated '{args.name}'")
    return 0


def cmd_remove(args, config_path):
    data = load(config_path)
    if args.name not in data:
        print(f"No entry named '{args.name}'.", file=sys.stderr)
        return 1
    del data[args.name]
    save(config_path, data)
    print(f"Removed '{args.name}'")
    return 0


def build_parser():
    parser = argparse.ArgumentParser(
        prog="libmanager",
        description="Track local filesystem paths to external SDKs/libraries in one central file.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to the libraries YAML file "
        "(default: $LIBMANAGER_HOME/libraries.yaml or ~/.libmanager/libraries.yaml)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_where = sub.add_parser("where", help="Print the path to the central file")
    p_where.set_defaults(func=cmd_where)

    p_init = sub.add_parser("init", help="Create the central file with seed entries (android_sdk, esp32)")
    p_init.add_argument("--force", action="store_true", help="Overwrite an existing file")
    p_init.set_defaults(func=cmd_init)

    p_list = sub.add_parser("list", help="List all tracked entries")
    p_list.set_defaults(func=cmd_list)

    p_get = sub.add_parser("get", help="Print the path (or a field) for an entry")
    p_get.add_argument("name")
    p_get.add_argument("--field", help="Print a specific field instead of 'path'")
    p_get.set_defaults(func=cmd_get)

    p_add = sub.add_parser("add", help="Add a new entry")
    p_add.add_argument("name")
    p_add.add_argument("--path", required=True, help="Filesystem path to the SDK/library")
    p_add.add_argument("--description", help="Human-readable description")
    p_add.add_argument("--type", help="Category, e.g. sdk, toolchain, library (default: sdk)")
    p_add.add_argument("--set", action="append", metavar="KEY=VALUE", help="Additional custom field, repeatable")
    p_add.add_argument("--force", action="store_true", help="Overwrite an existing entry with the same name")
    p_add.set_defaults(func=cmd_add)

    p_edit = sub.add_parser("edit", help="Edit fields of an existing entry")
    p_edit.add_argument("name")
    p_edit.add_argument("--path", help="New filesystem path")
    p_edit.add_argument("--description", help="New description")
    p_edit.add_argument("--type", help="New category")
    p_edit.add_argument("--set", action="append", metavar="KEY=VALUE", help="Additional custom field, repeatable")
    p_edit.set_defaults(func=cmd_edit)

    p_remove = sub.add_parser("remove", help="Remove an entry")
    p_remove.add_argument("name")
    p_remove.set_defaults(func=cmd_remove)

    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    config_path = args.config or get_config_path()
    try:
        return args.func(args, config_path)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
