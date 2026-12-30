"""Do plates named by a relative folder read as they do by a whole one? (the cloud job names them so)"""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, "C:/Nerodyn/wt/story/tools/film")
import encode as E, inspect
print([n for n in dir(E.Plates) if not n.startswith("__")])
print(inspect.signature(E.Plates.__init__))
