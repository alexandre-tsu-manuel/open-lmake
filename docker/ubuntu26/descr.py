# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

docker_from = 'ubuntu:26.04'
release     = '7.0.0-43-generic'

compulsory = (
	'git'
,	'groff'
,	'm4'
,	'python3-dev'
,	'wget'
)

optional = (
	'gcc-16 g++-16'
,	'libpcre2-dev'
,	'libslurm-dev'
,	'libzstd-dev'
,	'python3-venv'
)

qemu = (
	'clang'               # necessary to compile ebpf
,	'libbpf-dev'          # ebpf only works on qemu
,	'linux-image-generic'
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
)

# tiny-initramfs (loaded from linux-* package) does not handle compression properly, replace it with initramfs-tools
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
	# tiny-initramfs (loaded from linux-* package) does not handle compression properly, replace it with initramfs-tools
,	'''
		apt-get install -y --no-install-recommends initramfs-tools                    \\
	&&	apt-get purge   -y                         tiny-initramfs tiny-initramfs-core
	'''
,	'apt-get clean'
)
