"""The film's own frames with the next person in them: bl.py shot_next.py -- out=DIR w=960 spp=48 times=... parts=hall,board,person"""
import runpy
import sys
sys.path.insert(0, "C:/Nerodyn/wt/farm/film")
sys.path.insert(0, "C:/Nerodyn/story-film/person/next")
import person
print("person from", person.__file__, flush=True)
sys.path.pop(0)
runpy.run_path("C:/Nerodyn/wt/farm/film/shot.py", run_name="__main__")
