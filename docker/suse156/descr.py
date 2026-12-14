# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

docker_from = 'opensuse/leap:15.6'

compulsory = (
	'gcc13-c++'
,	'git'
,	'groff'
,	'gzip'
,	'hostname'
,	'm4'
,	'python3-devel'
,	'tar'
,	'wget'
)

optional = (
	'clang'
,	'pcre2-devel'
,	'slurm-devel'
)

ancillary = (
	'gdb'
,	'sudo'
,	'vim'
)

cmds = (
	'''
		zypper refresh                            \\
	&&	zypper update -y                          \\
	&&	zypper install -y gcc-c++ make util-linux
	'''
,	f"zypper install -y {' '.join(compulsory)}"
,	f"zypper install -y {' '.join(optional  )}"
,	f"zypper install -y {' '.join(ancillary )}"
)
