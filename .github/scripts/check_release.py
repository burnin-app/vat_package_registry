"""Checks that a pull request publishes one release, under the account that opened it."""

import base64
import json
import os
import re
import sys
import tomllib
import urllib.request
from pathlib import Path

RELEASE = re.compile(r"packages/([A-Za-z0-9][A-Za-z0-9_-]*)/([0-9A-Za-z.+-]+)\.toml")
MAX_FILES = 100


class Refused(Exception):
    pass


def publisher_id(release):
    user = release.get("published_by")
    return str(user.get("id", "")) if isinstance(user, dict) else ""


def owner_id(packages, name):
    """Whoever was the first to publish the package under their account."""
    folder = packages / name
    files = folder.glob("*.toml") if folder.is_dir() else []
    releases = [tomllib.loads(f.read_text("utf-8")) for f in files]
    signed = [r for r in releases if publisher_id(r)]
    first = min(signed, key=lambda r: r.get("published_unix", 0), default=None)
    return publisher_id(first) if first else None


def check(files, read, packages, author_id, author):
    """`files`: (status, path) of everything the pull request changes. `read(path)`: its text."""
    if not any(path.lower().startswith("packages/") for _, path in files):
        return "No release in this pull request."
    if len(files) != 1:
        raise Refused("A release changes exactly one file.")
    status, path = files[0]
    match = RELEASE.fullmatch(path)
    if not match:
        raise Refused(f"{path} is not packages/<name>/<version>.toml.")
    name, version = match.groups()

    # GitHub allows names that differ only in upper and lower case, Windows doesn't.
    for other in packages.iterdir() if packages.is_dir() else []:
        if other.name != name and other.name.lower() == name.lower():
            raise Refused(f"There already is a package {other.name}.")

    if status not in ("added", "modified"):
        raise Refused("Published releases can't be removed or renamed. Yank them instead.")
    try:
        release = tomllib.loads(read(path))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
        raise Refused(f"{path} can't be read: {e}") from e
    if release.get("name") != name or str(release.get("version")) != version:
        raise Refused("Name and version in the file don't match its path.")

    publisher = publisher_id(release)
    if not publisher:
        raise Refused("The release has no publisher. Set your GitHub user name in the settings "
                      "of Burnin's Packages view and publish again.")
    if publisher != author_id:
        raise Refused(f"The release names another publisher than {author}, who opened this pull "
                      "request. Correct the GitHub user name in the settings, or sign in to "
                      "GitHub with the right account, and publish again.")
    owner = owner_id(packages, name)
    if owner and owner != author_id:
        raise Refused(f"{name} belongs to someone else.")

    if status == "modified":
        before = tomllib.loads((packages.parent / path).read_text("utf-8"))
        before.pop("yanked", None)
        release.pop("yanked", None)
        if before != release:
            raise Refused("A published release can't be changed, only yanked. Publish a new version.")
    return f"{name} {version} is published by {author}."


def api(path):
    request = urllib.request.Request(
        f"https://api.github.com/repos/{os.environ['REPO']}/{path}",
        headers={
            "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
            "Accept": "application/vnd.github+json",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def main():
    changed = api(f"pulls/{os.environ['PR']}/files?per_page={MAX_FILES}")
    blobs = {f["filename"]: f["sha"] for f in changed}
    files = [(f["status"], f["filename"]) for f in changed]
    # the old place of a moved file counts as well
    files += [("removed", f["previous_filename"]) for f in changed if "previous_filename" in f]
    if len(changed) == MAX_FILES:
        raise Refused("Too many files for one pull request.")

    def read(path):
        return base64.b64decode(api(f"git/blobs/{blobs[path]}")["content"]).decode("utf-8")

    print(check(files, read, Path("packages"), os.environ["AUTHOR_ID"], os.environ["AUTHOR"]))


if __name__ == "__main__":
    try:
        main()
    except Refused as e:
        print("::error::" + " ".join(str(e).split()))
        sys.exit(1)
