"""Keep records-only SDK pins verifiable against the last full main Build."""
import json
import os
from pathlib import Path
import re
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def candidates(event, before, read=git):
    """Return possible full Build tips, or require the entire matrix on this push."""
    if event != "push" or not before or before == "0"*40:
        return []
    code = read("log", "-1", "--first-parent", "--format=%H", "HEAD", "--", ".",
                ":(exclude)todo/**", ":(exclude)docs/reviews/**")
    if not code:
        return []
    # A push can end in a review commit. Only the first push containing code
    # can prove it, and only when the rest of that push changed records alone.
    chain = [code, *read("rev-list", "--first-parent", "--reverse", code+"..HEAD").splitlines()]
    if before not in chain[:-1]:
        return []
    return chain[:chain.index(before)+1]


def github(path):
    return json.loads(subprocess.check_output(["gh", "api", "repos/{owner}/{repo}/actions/" + path]))


def proof(chain, api=github):
    required = {"live"}
    for system, count in (("ubuntu-latest", 2), ("windows-latest", 4)):
        required.update(f"{system} {i}/{count}" for i in range(1, count+1))
    for sha in chain:
        runs = api("workflows/build.yml/runs?branch=main&event=push&head_sha=" + sha)["workflow_runs"]
        if not runs:
            continue
        run = runs[0]
        if (run["head_sha"] != sha or run["head_branch"] != "main" or run["event"] != "push"
                or run["status"] != "completed" or run["conclusion"] != "success"):
            raise RuntimeError(f"Expected a green main Build for {sha}, got {run['html_url']}")
        jobs = api(f"runs/{run['id']}/jobs")["jobs"]
        for job in jobs:
            if job["conclusion"] != "success":
                raise RuntimeError(f"{run['html_url']} did not pass {job['name']}")
            name = job["name"]
            match = re.fullmatch(r"build \(([^,]+), .+, (\d+/\d+)\)", name)
            if match:
                required.discard(" ".join(match.groups()))
            elif name == "live":
                required.discard(name)
        if required:
            raise RuntimeError(f"{run['html_url']} lacks {sorted(required)}")
        return run
    raise RuntimeError(f"No full main Build for {chain[0]}")


def main():
    chain = candidates(os.environ["GITHUB_EVENT_NAME"], os.environ.get("BEFORE"))
    if chain:
        run = proof(chain)
        message = f"Code {chain[0]} passed all six shards and live in [Build {run['head_sha']}]({run['html_url']})."
    else:
        message = "Run all six build shards and live on this revision."
    print(message)
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        print(message, file=summary)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        print("full=" + ("false" if chain else "true"), file=output)


if __name__ == "__main__":
    main()
