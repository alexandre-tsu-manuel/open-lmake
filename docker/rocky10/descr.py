# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

docker_from = 'rockylinux/rockylinux:10'

compulsory = (
	'diffutils'
,	'findutils'
,	'gcc gcc-c++ libstdc++-static'
,	'git'
,	'groff'
,	'hostname'
,	'm4'
,	'python3 python3-devel'
,	'wget'
)

optional = (
	'pcre2 pcre2-devel'
,)

qemu = (
	'bpftool libbpf-devel' # ebpf only works on qemu
,	'clang'                # necessary to compile ebpf
,	'kernel kernel-devel'
,	'sudo'
)

ancillary = (
	'procps-ng'
,)

cmds = (
	'''
		dnf update  -y                               \\
	&&	dnf install -y epel-release                  \\
	&&	dnf install -y 'dnf-command(config-manager)' \\
	&&	dnf config-manager --set-enabled crb
	'''
,	f"dnf install -y {' '.join(compulsory)}"
,	f"dnf install -y {' '.join(optional  )}"
	# tini is not available as a package
,	f'''
		dnf install -y {' '.join(qemu)}                                                                     \\
	&&	wget -O /usr/bin/tini "https://github.com/krallin/tini/releases/download/v0.19.0/tini-static-amd64" \\
	&&	chmod a+x /usr/bin/tini
	'''
,	f"dnf install -y {' '.join(ancillary )}"
,	'dnf clean all'
,	'''
		kver=$(ls /lib/modules | sort -V | tail -n 1) \\
	&&	dracut                                        \\
			--force                                                  \\
			--no-hostonly                                            \\
			--kver $kver                                             \\
			--add-drivers "virtio_blk virtio_pci virtio_ring virtio" \\
			/boot/initramfs-$kver.img
	'''
)
