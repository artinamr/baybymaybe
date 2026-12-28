"""
Run Blender without drowning the laptop: two at a time at most, and only when
there is memory for it. Use this for EVERY local Blender run.

    python tools/bl.py film/shot.py -- <args>
"""
import ctypes
import os
import subprocess
import sys
import time

BL = os.environ.get("BLENDER", r"C:\Nerodyn\tools\blender\blender-5.3.1-windows-x64\blender.exe")
LOCKS = r"C:\Nerodyn\story-film\locks"
SLOTS = 2
NEED = 1100  # MB free before another may start


class MS(ctypes.Structure):
    _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in ("tp", "ap", "tpf", "apf", "tv", "av", "ax")]


def free_mb():
    m = MS()
    m.n = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ap / 1e6


def alive(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    c = ctypes.c_ulong()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(c))
    ctypes.windll.kernel32.CloseHandle(h)
    return c.value == 259


def take():
    os.makedirs(LOCKS, exist_ok=True)
    while True:
        for i in range(SLOTS):
            p = os.path.join(LOCKS, f"slot{i}")
            try:
                if os.path.exists(p) and not alive(int(open(p).read() or 0)):
                    os.remove(p)
            except (OSError, ValueError):
                pass
            if free_mb() < NEED:
                continue
            try:
                f = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.write(f, str(os.getpid()).encode())
                os.close(f)
                return p
            except OSError:
                continue
        time.sleep(1.0)


if __name__ == "__main__":
    slot = take()
    try:
        r = subprocess.run([BL, "-b", "--factory-startup", "-noaudio", "--python-exit-code", "3", "-P", *sys.argv[1:]], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        for line in r.stdout.splitlines():
            if line.strip() and not line.startswith(("Blender 5", "Fra:", "Saved:", "Time:", "Blender quit")) and "| Mem:" not in line:
                print(line)
        code = r.returncode
    finally:
        try:
            os.remove(slot)
        except OSError:
            pass
    sys.exit(code)
