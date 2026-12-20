# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

docker_from = 'rockylinux:9'

compulsory = (
	'gcc gcc-c++ libstdc++-static'
,	'git'
,	'groff'
,	'm4'
,	'python3 python3-devel'
,	'wget'
)

optional = (
	'gcc-toolset-12 gcc-toolset-12-libstdc++-devel'
,	'gcc-toolset-12-libstdc++-devel.i686 glibc-devel.i686 libgcc.i686'
,	'pcre2 pcre2-devel'
#,	'slurm slurm-slurmd slurm-libpmi slurm-munge slurm-devel' # does not work
)

qemu = (
	'bpftool libbpf-devel' # ebpf only works on qemu
,	'clang'                # necessary to compile ebpf
,	'kernel kernel-devel'
,	'kmod'
,	'passwd'
,	'sudo'
,	'tini'
,	'xterm'
)

ancillary = (
	'strace'
,	'vim'
)

cmds = (
	'''
		dnf update  -y                               \\
	&&	dnf install -y epel-release dnf-plugins-core \\
	&&	dnf config-manager --set-enabled crb
	'''
,	f"dnf install -y {' '.join(compulsory)}"
,	f"dnf install -y {' '.join(optional  )}"
,	f"dnf install -y {' '.join(qemu      )}"
,	f"dnf install -y {' '.join(ancillary )}"
,	'dnf clean all'
	# regenerate initramfs as docker image does not contain the adequate drivers to boot qemu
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

extra_path = '/opt/rh/gcc-toolset-12/root/usr/bin'
