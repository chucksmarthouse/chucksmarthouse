# Lib Manager

A single source of truth for where external SDKs and libraries live on your
machine, so every project you work on can look up a path instead of
hardcoding (or re-guessing) it.

Lib Manager keeps one YAML file — the **central file** — with an entry per
SDK/library, and gives you a small CLI to add, edit, list, and remove
entries. A full UI is planned for later; for now this is the CLI-only
foundation.

## Why

When you're juggling several projects that each depend on external SDKs
(Android SDK, ESP-IDF, etc.), the install path is usually different on every
machine and every OS. Instead of every project's build scripts hardcoding a
guess, they can ask Lib Manager: `libmanager get android_sdk`.

## Install

```bash
pip install -e .
```

This installs the `libmanager` command (via `pyproject.toml`'s
`[project.scripts]` entry point). You can also run it without installing:
`python -m libmanager <command>`.

## The central file

By default, entries live in:

```
~/.libmanager/libraries.yaml
```

Override the directory with the `LIBMANAGER_HOME` environment variable, or
point any single command at a specific file with `--config <path>`.

### Schema

```yaml
android_sdk:
  path: /home/you/Android/Sdk
  description: Android SDK root (contains platform-tools, build-tools, etc.)
  type: sdk
  updated: '2026-08-07'
esp32:
  path: /home/you/esp/esp-idf
  description: ESP-IDF root directory (ESP32 development framework)
  type: sdk
  updated: '2026-08-07'
```

Each entry is a mapping keyed by a short name. `path`, `description`,
`type`, and `updated` are set by the CLI; you can attach arbitrary extra
fields with `--set key=value` (e.g. a specific tool's path, a version
string).

## CLI usage

```bash
# Create the central file, seeded with android_sdk and esp32 placeholders
libmanager init

# See where the central file is
libmanager where

# List all entries
libmanager list

# Set a path (also works to create a brand-new entry)
libmanager add android_sdk --path /home/you/Android/Sdk \
  --description "Android SDK root"

libmanager add esp32 --path /home/you/esp/esp-idf \
  --description "ESP-IDF root directory"

# Read a path back (e.g. from another project's build script)
libmanager get android_sdk
# -> /home/you/Android/Sdk

# Update just the path on an existing entry
libmanager edit android_sdk --path /opt/android-sdk

# Attach a custom field, e.g. a specific toolchain path
libmanager edit esp32 --set idf_tools=/home/you/.espressif

# Read a custom field back
libmanager get esp32 --field idf_tools

# Remove an entry
libmanager remove esp32
```

If an entry hasn't had its path set yet (e.g. right after `libmanager init`),
`get` exits non-zero and prints a message to stderr, so it's safe to use in
scripts.

## Using it from another project

Any language can read the YAML file directly, or shell out to the CLI.
Shell example:

```bash
ANDROID_SDK="$(libmanager get android_sdk)" || {
  echo "Run 'libmanager add android_sdk --path ...' first" >&2
  exit 1
}
export ANDROID_SDK
```

## Roadmap

- [x] Central YAML file + CLI (init/list/get/add/edit/remove)
- [ ] Full UI for browsing and editing entries
