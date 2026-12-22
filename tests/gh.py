"""gh in place of GitHub's own, for the workflows' shell scripts (test_ci.py): the commands they give and no other, on
the repository kept in the JSON file GH_STATE. Its releases are {tag: {"draft", "prerelease", "assets"}}, "sha" is the
commit of the tag asked for, "status" where the commit built stands to another, "rolling" the tag's commit. "fails",
as [3, "after"], answers the third rename of a file with an error, "before" or "after" it took effect; "damaged" names
an uploaded file whose digest is another; "pages" is the error in place of the repository's Pages. "calls" keeps the
arguments of each "gh release create" and "edit"."""
import hashlib
import json
import os
import subprocess
import sys


def option(name):
    """The value after an option, None where it is not given"""
    return ARGS[ARGS.index(name) + 1] if name in ARGS else None


def field(name):
    """The value of a field given as -f name=value"""
    return next(arg.partition("=")[2] for arg in ARGS if arg.startswith(f"{name}="))


def answer(value):
    """The JSON GitHub answers, through --jq as gh filters it"""
    if query := option("--jq"):
        subprocess.run(["jq", "-r", query], input=json.dumps(value), text=True, check=True)


def rename(asset):
    """Give a file of Latest build the name asked for, but where another has it"""
    STATE["renames"] = STATE.get("renames", 0) + 1
    count, when = STATE.get("fails", (0, ""))
    fails = STATE["renames"] == count
    if fails and when == "before":
        return "gh: Server Error (HTTP 502)"
    if any(a["name"] == field("name") and a is not asset for a in ROLLING["assets"]):
        return "gh: Validation Failed (HTTP 422)"
    asset["name"] = field("name")
    return "gh: Server Error (HTTP 502)" if fails else None


def api(path):
    """gh api: a string is its error"""
    method = option("-X") or "GET"
    if path.startswith("releases/assets/"):
        asset = next(a for a in ROLLING["assets"] if a["id"] == int(path.rsplit("/", 1)[1]))
        return rename(asset) if method == "PATCH" else ROLLING["assets"].remove(asset)
    if (method, path) == ("PATCH", "git/refs/tags/rolling"):
        STATE["rolling"] = field("sha")
        return None
    if path == "pages" and STATE.get("pages"):
        return STATE["pages"]
    tag = {"ref": "refs/tags/rolling", "object": {"sha": STATE.get("rolling")}}
    return answer({
        "git/matching-refs/tags/rolling": [tag] if "rolling" in STATE else [],
        "compare": {"status": STATE.get("status")},
        "commits": {"sha": STATE.get("sha")},
        "releases?per_page=100": [{"tag_name": name, **r} for name, r in STATE["releases"].items()],
        "releases/tags/rolling": {"id": 1},
        "releases/1/assets?per_page=100": ROLLING["assets"],
        "pages": {},
    }[path.split("/")[0] if path.startswith(("compare/", "commits/")) else path])


def release(command, tag):
    """gh release: a string is its error"""
    releases = STATE["releases"]
    if command == "view":
        if tag not in releases:
            return "release not found"
        return answer({"isDraft": releases[tag]["draft"], "assets": releases[tag]["assets"]})
    if command == "upload":
        for path in (arg for arg in ARGS[3:] if not arg.startswith("--")):
            name = os.path.basename(path)
            if any(a["name"] == name for a in releases[tag]["assets"]):
                return f"asset under the same name already exists: [{name}]"
            with open(path, "rb") as f:
                digest = "0" if name == STATE.get("damaged") else hashlib.sha256(f.read()).hexdigest()
            STATE["id"] = STATE.get("id", 100) + 1
            releases[tag]["assets"].append({"id": STATE["id"], "name": name, "digest": f"sha256:{digest}"})
        return None
    STATE.setdefault("calls", []).append(ARGS[1:])
    if command == "create":
        releases[tag] = {"draft": "--draft" in ARGS, "prerelease": False, "assets": []}
    elif command == "edit":
        releases[tag] |= {"draft": False, "prerelease": "--prerelease" in ARGS}
    else:
        return f"tests/gh.py has no release {command}"
    return None


if __name__ == "__main__":
    ARGS = sys.argv[1:]
    with open(os.environ["GH_STATE"], encoding="utf-8") as kept:
        STATE = json.load(kept)
    ROLLING = STATE["releases"].get("rolling", {"assets": []})
    if ARGS[0] == "api":
        error = api(next(arg for arg in ARGS if arg.startswith("repos/")).split("/", 3)[3])
    else:
        error = release(*ARGS[1:3])
    with open(os.environ["GH_STATE"], "w", encoding="utf-8") as kept:
        json.dump(STATE, kept)
    sys.exit(error)
