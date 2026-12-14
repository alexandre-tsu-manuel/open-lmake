# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

docker_from = 'debian:bookworm-slim'

compulsory = (
	'diffutils'
,	'git'
,	'groff'
,	'hostname'
,	'm4'
,	'python3-dev'
,	'wget'
)

optional = (
	'clang'
,	'libpcre2-dev'
,	'libslurm-dev'
,	'libzstd-dev'
,	'python3-venv'
)

# not necessary for lmake
ancillary = (
	'gdb'
,	'procps'
)

# necessary to build and install debian package
debian = (
	'dh-make devscripts debhelper equivs apparmor dh-apparmor'
,	'ed'
,	'sudo'
)

cmds = (
	'''
		apt-get update --fix-missing       \\
	&&	apt-get install -y build-essential
	'''
,	f"apt-get install -y {' '.join(compulsory)}"
,	f"apt-get install -y {' '.join(optional  )}"
,	f"apt-get install -y {' '.join(ancillary )}"
,	f"apt-get install -y {' '.join(debian    )}"
,	'apt-get clean'
)
