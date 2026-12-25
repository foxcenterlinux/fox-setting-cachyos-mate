#!/usr/bin/python3
# Fox — „Приложения“: пуска избрания вариант (1 = редове, 2 = страници). Изборът е в ~/.config/fox-vid/prilozhenia
import os, sys
d = os.path.dirname(os.path.realpath(__file__))
try:
    v = open(os.path.expanduser("~/.config/fox-vid/prilozhenia")).read().strip()
except Exception:
    v = "2"
p = os.path.join(d, "fox-prilozhenia-%s.py" % ("1" if v == "1" else "2"))
os.execv(sys.executable, [sys.executable, p] + sys.argv[1:])
