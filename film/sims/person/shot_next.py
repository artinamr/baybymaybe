"""The film's own frames with a person who is not published yet: NEWP=<folder with person.py> bl.py shot_next.py -- out=DIR w=1440 spp=12 frames=2415:2521:3 part=0.36,0.05,1,1 parts=hall,board,drive,person (as film/shot.py)"""
import os
import runpy
import sys
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
sys.path.insert(0, os.environ.get("NEWP", "C:/Nerodyn/story-film/person/next"))
import person
print("person from", person.__file__, flush=True)
sys.path.pop(0)
import ctypes
ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
runpy.run_path("C:/Nerodyn/wt/farm/film/shot.py", run_name="__main__")
