# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

# lmake must work when launched with SIGCHLD ignored (e.g. from a wrapper that does not care about its children)
# currently : lmake_server inherits it, so its children are reaped by the kernel and, depending on version :
# - it hangs while reading Lmakefile.py as SIGCHLD is never received
# - or it crashes after qsub/qstat with sge backend : "assertion violation : cannot wait for pid"

if __name__!='__main__' :

	import lmake
	from lmake.rules import Rule

	lmake.manifest = ('Lmakefile.py',)

	class Dut(Rule) :
		target = 'dut'
		cmd    = ''

else :

	import os
	import signal

	import ut

	signal.signal(signal.SIGCHLD,signal.SIG_IGN)
	proc = ut.lmake( 'dut' , done=1 , wait=False ) # server inherits ignored SIGCHLD
	signal.signal(signal.SIGCHLD,signal.SIG_DFL)   # but we want to be able to wait for lmake
	try :
		proc.proc.wait(timeout=20)
	except :
		os.kill( int(open('LMAKE/server').read().split()[1]) , signal.SIGKILL ) # dont leave a hung server behind
		proc.proc.kill()
		raise
	proc()
