"""Compile a freestanding DLL (no Windows SDK on this machine): build.py x.c x.dll"""
import os, subprocess, sys
VC = r"C:\Program Files (x86)\Microsoft Visual Studio\2019\BuildTools\VC\Tools\MSVC\14.29.30133"
src, out = sys.argv[1:3]
B = os.path.join(VC, "bin", "Hostx64", "x64")
env = dict(os.environ, PATH=B + ";" + os.environ["PATH"], INCLUDE=os.path.join(os.path.dirname(os.path.abspath(__file__)), "stub") + ";" + os.path.join(VC, "include"), LIB=os.path.join(VC, "lib", "x64"))
cmd = [os.path.join(B, "cl.exe"), "/nologo", "/O2", "/Oi", "/fp:fast", "/arch:AVX2", "/GS-", "/Gs9999999", "/LD", src, "/Fe:" + out, "/link", "/NODEFAULTLIB", "/NOENTRY", "/STACK:8000000"]
r = subprocess.run(cmd, env=env, capture_output=True, text=True, cwd=os.path.dirname(os.path.abspath(src)))
print(r.stdout[-3000:], r.stderr[-3000:])
sys.exit(r.returncode)
