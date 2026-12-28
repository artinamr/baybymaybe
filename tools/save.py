"""
THE FULL SAVE: everything needed to pick the film up again after the laptop has been off (or lost).

    python tools/save.py             on the laptop and online
    python tools/save.py --local     on the laptop only
    python tools/save.py --auto 15   every 15 minutes, quietly, until stopped: what is in the two working folders at that
                                     moment goes online as the branches save/film and save/story (nobody's work is touched:
                                     no commit here, no index, no branch moves)

On the laptop, in C:/Nerodyn/story-film/save:
    all-branches.bundle    every branch of the site's repository, also those never pushed (git clone it like a repository)
    uncommitted/<folder>   what is changed but not committed in any working copy: a patch, and the new files
    scratch/               the session's own small tools and pictures (their real home is a temp folder that Windows may empty)
    session/               the conversation so far and the notes Claude keeps for itself
Online (the site's own repository, two side branches; never master, so nothing goes live):
    farm/film              the whole film's source, its tools, these notes
    story/film             the player and the page
"""
import glob
import os
import shutil
import subprocess
import sys
import tempfile
import time

FARM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
STORY = "C:/Nerodyn/wt/story"
SAVE = "C:/Nerodyn/story-film/save"
SCRATCH = max(glob.glob(os.path.join(tempfile.gettempdir(), "claude", "s", "*", "scratchpad")), key=os.path.getmtime, default="")
CLAUDE = os.path.expanduser("~/.claude/projects/C--Nerodyn-baybymaybe")


def git(d, *a, quiet=False):
    r = subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode and not quiet:
        print("GIT", d, a[:2], r.stderr.strip()[-300:])
    return r.stdout


def copy(a, b):
    """The newer files of a folder into another (nothing is ever taken away there)."""
    n = 0
    for r, ds, fs in os.walk(a):
        ds[:] = [d for d in ds if d not in ("__pycache__", "node_modules")]
        for f in fs:
            s, t = os.path.join(r, f), os.path.join(b, os.path.relpath(os.path.join(r, f), a))
            try:
                if os.path.exists(t) and os.path.getsize(t) == os.path.getsize(s) and os.path.getmtime(t) >= os.path.getmtime(s) - 2:
                    continue
                os.makedirs(os.path.dirname(t), exist_ok=True)
                shutil.copy2(s, t)
                n += 1
            except OSError as e:
                print("  not copied:", s, e.strerror)
    return n


def local():
    os.makedirs(SAVE, exist_ok=True)
    # 1. every branch
    b = os.path.join(SAVE, "all-branches.bundle")
    git(FARM, "bundle", "create", b + ".new", "--all")
    if "is okay" in subprocess.run(["git", "-C", FARM, "bundle", "verify", b + ".new"], capture_output=True, text=True).stderr:
        os.replace(b + ".new", b)
        print("bundle", os.path.getsize(b) // 10 ** 6, "MB, checked")
    else:
        print("THE BUNDLE DID NOT PASS ITS CHECK")
    # 2. what is not committed anywhere
    for d in [x[9:] for x in git(FARM, "worktree", "list", "--porcelain").splitlines() if x.startswith("worktree ")]:
        if not os.path.isdir(d):
            continue
        st = git(d, "status", "--porcelain")
        if not st.strip():
            continue
        t = os.path.join(SAVE, "uncommitted", os.path.basename(d))
        os.makedirs(t, exist_ok=True)
        p = subprocess.run(["git", "-C", d, "diff", "HEAD", "--binary"], capture_output=True).stdout
        open(os.path.join(t, "changes.patch"), "wb").write(p)
        open(os.path.join(t, "at.txt"), "w").write(git(d, "log", "-1", "--format=%H %D %s"))
        n = 0
        for f in git(d, "ls-files", "--others", "--exclude-standard", "-z").split("\0"):
            if f and "__pycache__" not in f:
                s, q = os.path.join(d, f), os.path.join(t, "new-files", f)
                if not (os.path.exists(q) and os.path.getsize(q) == os.path.getsize(s)):
                    os.makedirs(os.path.dirname(q), exist_ok=True)
                    shutil.copy2(s, q)
                n += 1
        print(f"  {os.path.basename(d)}: patch {len(p) // 1000} KB, {n} new files")
    # 3. the session's own things
    if SCRATCH and os.path.isdir(SCRATCH):
        print("scratch:", copy(SCRATCH, os.path.join(SAVE, "scratch")), "files")
    print("memory:", copy(os.path.join(CLAUDE, "memory"), os.path.join(SAVE, "session", "memory")), "files")
    for f in glob.glob(CLAUDE + "/*.jsonl"):
        if time.time() - os.path.getmtime(f) < 3 * 86400:
            shutil.copy2(f, os.path.join(SAVE, "session"))
            print("conversation", os.path.basename(f)[:8], os.path.getsize(f) // 10 ** 6, "MB")


def online():
    # The notes go along with the source.
    os.makedirs(os.path.join(FARM, "notes"), exist_ok=True)
    for f in ["C:/Nerodyn/story-film/NOTES.md", *glob.glob(SAVE + "/*.md")]:
        shutil.copy2(f, os.path.join(FARM, "notes", os.path.basename(f)))
    git(FARM, "add", "-A")
    if git(FARM, "status", "--porcelain").strip():
        git(FARM, "commit", "-q", "-m", "Save point: the film's source, tools and notes\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>")
    for d, b in ((FARM, "farm/film"), (STORY, "story/film")):
        git(d, "push", "-q", "origin", f"{b}:{b}")
        here, there = git(d, "rev-parse", b).strip(), git(d, "ls-remote", "origin", "refs/heads/" + b).split("\t")[0].strip()
        dirty = len(git(d, "status", "--porcelain").splitlines())
        print(f"{b}: {'SAVED ONLINE' if here == there else 'NOT THE SAME ONLINE'} {here[:7]}" + (f" ({dirty} files not committed yet)" if dirty else ""))


def snap():
    """What is in the two working folders right now, half finished or not, as one commit on a branch of its own."""
    out = []
    for f in ["C:/Nerodyn/story-film/NOTES.md", *glob.glob(SAVE + "/*.md")]:
        shutil.copy2(f, os.path.join(FARM, "notes", os.path.basename(f)))
    for d, b in ((FARM, "save/film"), (STORY, "save/story")):
        idx = git(d, "rev-parse", "--git-path", "index").strip()
        idx = idx if os.path.isabs(idx) else os.path.join(d, idx)
        tmp = os.path.join(tempfile.gettempdir(), "nd-" + b.replace("/", "-") + ".index")
        shutil.copy2(idx, tmp)
        env = dict(os.environ, GIT_INDEX_FILE=tmp)
        run = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, encoding="utf8", errors="replace", env=env)
        run("add", "-A")
        tree = run("write-tree").stdout.strip()
        head = git(d, "rev-parse", "HEAD").strip()
        msg = "Automatic save: what was in the folder\n\nCo-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>"
        c = run("commit-tree", tree, "-p", head, "-m", msg).stdout.strip()
        os.remove(tmp)
        if not c:
            out.append(b + ": NO COMMIT")
            continue
        r = run("push", "-q", "--force", "origin", f"{c}:refs/heads/{b}")
        there = git(d, "ls-remote", "origin", "refs/heads/" + b).split("\t")[0].strip()
        out.append(f"{b}: {'online' if there == c else 'NOT ONLINE ' + r.stderr.strip()[-200:]} {c[:7]}")
    if SCRATCH and os.path.isdir(SCRATCH):
        copy(SCRATCH, os.path.join(SAVE, "scratch"))
    copy(os.path.join(CLAUDE, "memory"), os.path.join(SAVE, "session", "memory"))
    return out


if __name__ == "__main__":
    a = time.time()
    if "--auto" in sys.argv:
        every = float(sys.argv[sys.argv.index("--auto") + 1]) * 60
        while True:
            try:
                print(time.strftime("%H:%M"), " | ".join(snap()), flush=True)
            except Exception as e:
                print(time.strftime("%H:%M"), "THE SAVE FAILED:", e, flush=True)
            time.sleep(every)
    if "--local" not in sys.argv:
        online()
    local()
    print(f"saved in {time.time() - a:.0f} s")
