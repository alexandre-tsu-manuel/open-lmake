# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

# in case the necesary packages are not found, it may come from a bad /etc/apt/sources.list
# and this may change from time to time. it has been seen that it was necessary to replace archive.ubuntu.com by fr.archive.ubuntu.com with a line such as :
# sed s://archive.ubuntu.com/://fr.archive.ubuntu.com/: -i.bak /etc/apt/sources.list

docker_from = 'ubuntu:24.04'
#release     = '6.8.0-136-generic'

compulsory = (
	'git'
,	'groff'
,	'm4'
,	'python3-dev'
,	'wget'
)

optional = (
	'gcc-multilib'
,	'g++-14'
,	'libpcre2-dev'
,	'libslurm-dev'
,	'libzstd-dev'
,	'llvm'
,	'python3-venv'
)

qemu = (
	'clang-20'          # necessary to compile ebpf
,	'libbpf-dev'        # ebpf only works on qemu
,	'linux-generic-7.0'
,	'linux-image-generic-7.0'
,	'linux-tools-common'
,	'linux-tools-generic'
,	'sudo'
,	'tini'
,	'xterm'
)

debian = (
	'dh-make devscripts debhelper equivs apparmor dh-apparmor'
,	'ed'
,	'sudo'
)

# not necessary for lmake
ancillary = (
	'gdb'
,	'vim'
,)

cmds = (
	'''
		apt-get update                     \\
	&&	apt-get install -y build-essential
	'''
,	f"apt-get install -y {' '.join(compulsory)}"
,	f"apt-get install -y {' '.join(optional  )}"
,	f"apt-get install -y {' '.join(qemu      )}"
,	f"apt-get install -y {' '.join(debian    )}"
,	f"apt-get install -y {' '.join(ancillary )}"
,	'apt-get clean'
)
