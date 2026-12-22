# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

# check that servers exit cleanly and leave no running job when they receive a SIGHUP, a SIGINT or a SIGTERM

import ut

if __name__!='__main__' :

	import lmake
	from lmake.rules import PyRule

	lmake.manifest = (
		'Lmakefile.py'
	,	'ut.py'
	)

	lmake.config.caches.my_cache = { 'dir':lmake.repo_root+'/CACHE' }

	class Dut(PyRule) :
		target = 'dut'
		cache  = 'my_cache'
		def cmd() :
			ut.trigger_sync(0)
			ut.wait_sync   (1)

else :

	import os
	import os.path as osp
	import signal
	import time

	ut.mk_syncs(2)

	os.makedirs('CACHE/LMAKE')
	print('size = 1<<20',file=open('CACHE/LMAKE/config.py','w'))

	def kill_server(admin_dir,sig) :
		pid = int(open(f'{admin_dir}/server').read().split()[1])
		assert pid>1,f'bad pid {pid}'                            # ensure we do not kill the world
		os.kill(pid,sig)
		for _ in range(100) :
			if not any( osp.exists(f'{admin_dir}/{f}') for f in ('server','lmake/rescue') ) : break
			time.sleep(0.1)
		else :
			raise RuntimeError(f'server did not exit cleanly in {admin_dir} upon {sig!r}')

	def job_execs() :
		res = []
		for p in os.listdir('/proc') :
			if not p.isdigit() : continue
			try :
				if osp.basename(os.readlink(f'/proc/{p}/exe'))=='job_exec' and os.readlink(f'/proc/{p}/cwd')==os.getcwd() : res.append(int(p))
			except OSError :
				pass         # process has vanished or belongs to another user
		return res

	for sig in (signal.SIGHUP,signal.SIGINT,signal.SIGTERM) :
		proc = ut.lmake( 'dut' , wait=False , rc=8 , new=... ) # rc=8 : server exits before reporting a status
		ut.wait_sync(0)
		assert job_execs()
		kill_server('CACHE/LMAKE',sig)                         # cache first as it exits by itself once lmake_server is dead
		kill_server('LMAKE'      ,sig)
		proc()
		for _ in range(50) :
			if not job_execs() : break
			time.sleep(0.1)
		else :
			raise RuntimeError(f'jobs are still running after {sig!r}')

	proc = ut.lmake( 'dut' , wait=False , done=1 , new=... )                                                                     # check repo and cache are still usable
	ut.wait_sync(0)
	pid, = job_execs()
	assert not int(next( l for l in open(f'/proc/{pid}/status') if l.startswith('SigBlk') ).split()[1],16) & 1<<signal.SIGTERM-1 # job_exec must stay killable
	ut.trigger_sync(1)
	proc()
