from pathlib import Path
import argparse
import os
import subprocess
import sys


def main() -> int:
    parser = argparse.ArgumentParser(description="Export game config tables.")
    parser.add_argument("--input", help="Config table directory. Default: cfg next to this script.")
    parser.add_argument("--output", help="Output JSON file. Default: dist/config.json next to this script.")
    parser.add_argument("--tool-dir", help="Path to config-exporter directory.")
    parser.add_argument(
        "--save-tool-dir",
        action="store_true",
        help="Force update config_exporter_path.txt next to this script.",
    )
    args = parser.parse_args()

    project_dir = Path(__file__).resolve().parent

    input_dir = Path(args.input).resolve() if args.input else project_dir / "cfg"
    output_file = Path(args.output).resolve() if args.output else project_dir / "dist" / "config.json"
    exporter_dir = find_exporter_dir(project_dir, args.tool_dir)

    if exporter_dir is None:
        print("Config exporter was not found.")
        print("Use one of these options:")
        print("  python export_config.py --tool-dir D:\\path\\to\\config-exporter")
        print("  set CONFIG_EXPORTER_DIR=D:\\path\\to\\config-exporter")
        print("  write the path into config_exporter_path.txt next to export_config.py")
        return 1

    exporter_script = exporter_dir / "bin" / "config-export.js"

    if not input_dir.exists():
        print(f"Config input directory does not exist: {input_dir}")
        return 1

    if not exporter_script.exists():
        print(f"Config exporter script does not exist: {exporter_script}")
        return 1

    if should_save_tool_dir(project_dir, exporter_dir, args.tool_dir or args.save_tool_dir):
        save_tool_dir(project_dir, exporter_dir)

    command = [
        "node",
        str(exporter_script),
        "--input",
        str(input_dir),
        "--output",
        str(output_file),
        "--pretty",
        "--require-id",
    ]

    print(f"Input : {input_dir}", flush=True)
    print(f"Output: {output_file}", flush=True)
    print(f"Tool  : {exporter_dir}", flush=True)

    result = subprocess.run(command, cwd=exporter_dir)
    return result.returncode


def find_exporter_dir(project_dir: Path, tool_dir_arg):
    candidates = []

    if tool_dir_arg:
        candidates.append(Path(tool_dir_arg).expanduser())

    config_path = get_tool_dir_config_path(project_dir)
    if config_path.exists():
        configured_path = config_path.read_text(encoding="utf8").strip()
        if configured_path:
            candidates.append(Path(configured_path).expanduser())

    env_tool_dir = os.environ.get("CONFIG_EXPORTER_DIR")
    if env_tool_dir:
        candidates.append(Path(env_tool_dir).expanduser())

    search_roots = unique_paths([project_dir, Path.cwd().resolve(), *project_dir.parents, *Path.cwd().resolve().parents])

    for root in search_roots:
        candidates.extend(
            [
                root / "config-exporter",
                root / "tools" / "config-exporter",
                root / "tool" / "config-exporter",
            ]
        )

    for candidate in unique_paths(candidates):
        resolved = candidate.resolve()
        if (resolved / "bin" / "config-export.js").exists():
            return resolved

    return None


def get_tool_dir_config_path(project_dir: Path) -> Path:
    return project_dir / "config_exporter_path.txt"


def should_save_tool_dir(project_dir: Path, exporter_dir: Path, force_update) -> bool:
    config_path = get_tool_dir_config_path(project_dir)

    if force_update:
        return True

    if not config_path.exists():
        return True

    saved_path = config_path.read_text(encoding="utf8").strip()
    if not saved_path:
        return True

    return Path(saved_path).expanduser().resolve() != exporter_dir.resolve()


def save_tool_dir(project_dir: Path, exporter_dir: Path) -> None:
    config_path = get_tool_dir_config_path(project_dir)
    config_path.write_text(str(exporter_dir), encoding="utf8")
    print(f"Saved tool path: {config_path}", flush=True)


def unique_paths(paths):
    result = []
    seen = set()

    for item in paths:
        path = Path(item)
        key = str(path).lower()

        if key in seen:
            continue

        seen.add(key)
        result.append(path)

    return result


if __name__ == "__main__":
    sys.exit(main())
