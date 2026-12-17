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
final      = f'''
	{{ ! getent passwd {uid} >/dev/null 2>/dev/null || userdel -r $( getent passwd {uid} | cut -d: -f1) ; }} \\
&&	useradd -m --uid {uid} --home-dir {home} {user}                                                          \\
&&	passwd -d {user}                                                                                         \\
&&	echo '{user} ALL = NOPASSWD: ALL' >> /etc/sudoers
'''

exec( open(descr).read() )

def prepare( depth , cmd ) :
	if True            : cmd = textwrap.dedent(cmd)
	if cmd[  :1]=='\n' : cmd = cmd[1:  ]
	if cmd[-1: ]=='\n' : cmd = cmd[ :-1]
	if True            : cmd = textwrap.indent(cmd,'\t'*depth)
	if True            : cmd = '\\\n'+cmd
	return cmd

sys.stdout.write(textwrap.dedent(f'''
	FROM {docker_from}

	ENV DEBIAN_FRONTEND=noninteractive

'''))

prev_nl = True
for cmd in (*cmds,final) :
	if '\n' in cmd :
		if not prev_nl : print()
		sys.stdout.write(textwrap.dedent(f'''
			RUN {prepare( 4 , cmd )}
		''')[1:])
		print()
		prev_nl = True
	else :
		print(f'RUN {cmd}')
		prev_nl = False

if not prev_nl : print()
sys.stdout.write(textwrap.dedent(f'''
	USER {uid}:{uid}
	ENV  USER={user}
	ENV  HOME={home}
	CMD  bash
''')[1:])
print()
if extra_path : print(f"ENV PATH={extra_path+':'}$PATH:/usr/sbin")
else          : print(f"ENV PATH={''            }$PATH:/usr/sbin")
