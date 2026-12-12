# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

import os
import pwd
import sys
import textwrap

argv = sys.argv
uid  = os.geteuid()
pw   = pwd.getpwuid(uid)
user = pw.pw_name
home = pw.pw_dir

if len(argv)!=2 : raise f'usage : {argv[0]} <descr.py>'
descr = argv[1]

extra_path = ''
cmd_pfx    = 'export DEBIAN_FRONTEND=noninteractive'
final      = f'''
	useradd -m --uid {uid} --home-dir {home} {user}   \\
&&	passwd -d {user}                                  \\
&&	echo '{user} ALL = NOPASSWD: ALL' >> /etc/sudoers
'''

exec( open(descr).read() )

def prepare( depth , cmd , pfx='' ) :
	if True                       : cmd = textwrap.dedent(cmd)[1:]
	if cmd[-1:]=='\n'             : cmd = cmd[:-1]
	if pfx                        : cmd = f'{pfx} ; \\\n{cmd}'
	if True                       : cmd = '\\\n'+cmd
	if True                       : cmd = textwrap.indent(cmd,'\t'*depth)
	if cmd.startswith('\t'*depth) : cmd = cmd[depth:]
	return cmd

sys.stdout.write(textwrap.dedent(f'''
	FROM {docker_from}

	RUN {prepare( 2 , cmd   , cmd_pfx )}
	RUN {prepare( 2 , final           )}

	USER {uid}:{uid}
	ENV  USER={user}
	ENV  HOME={home}
	CMD  bash
''')[1:])
if extra_path :
	sys.stdout.write(textwrap.dedent(f'''
		ENV     PATH={extra_path}:$PATH
	''')[1:])
