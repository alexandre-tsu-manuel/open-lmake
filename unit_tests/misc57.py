# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

if __name__!='__main__' :

	import lmake
	from lmake.rules import Rule

	lmake.manifest = ('Lmakefile.py',)

	lmake.config.backends.sge = {                # any ready remote backend triggers the bug, lmake.config.backends.slurm = {} does it as well if slurm is available
		'bin'  : lmake.repo_root+'/fake_sge/bin'
	,	'root' : lmake.repo_root+'/fake_sge'
	}
	#lmake.config.file_sync = 'dir'              # uncomment to work around the bug

	lmake.config.console.host_len = 0 # host is displayed as soon as a remote backend is configured, suppress it to keep ut parsing simple

	lmake.config.caches.my_cache = { 'dir':lmake.repo_root+'/CACHE' }

	class Dut(Rule) :
		target = 'dut'
		cache  = 'my_cache'
		cmd    = 'echo dut' # backend is local

else :

	import os
	import stat

	import lmake

	if 'sge' not in lmake.backends :
		print('sge not compiled in',file=open('skipped','w'))
		exit()

	import ut

	os.makedirs('fake_sge/bin')
	print('#!/bin/sh\necho 1',file=open('fake_sge/bin/qsub','w')) # just report a job id so that SGE daemon is sensed
	os.chmod('fake_sge/bin/qsub',0o755)

	os.makedirs( 'CACHE/LMAKE' , mode=stat.S_ISGID|stat.S_IRWXU|stat.S_IRWXG )
	print('size = 1<<20',file=open('CACHE/LMAKE/config.py','w'))

	ut.lmake( 'dut' , done=1 ) # populate cache

	os.system('mkdir bck ; mv LMAKE dut bck')

	ut.lmake( 'dut' , hit_done=1 ) # download from cache : lmake_server crashes here with v26.09.6

