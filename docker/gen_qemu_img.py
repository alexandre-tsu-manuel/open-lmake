# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

import os
import os.path as osp
import pwd
import sys
import textwrap

argv = sys.argv
pw   = pwd.getpwuid(os.geteuid())

if len(argv)!=5 : raise f'usage : {argv[0]} <descr.py> <root> <img-prefix> name'
descr =      argv[1]
root  = open(argv[2]).read().strip()
img   =      argv[3]
name  =      argv[4]

exec( open(descr).read() )

try    : vmlinuz
except : vmlinuz = "$(basename $(find $img-dir/boot -maxdepth 1     -name 'vmlinuz-*'                                   ! -name '*rescue*' | sort -V | tail -1))"
try    : initrd
except : initrd  = "$(basename $(find $img-dir/boot -maxdepth 1 '(' -name 'initramfs-*.img' -o -name 'initrd.img-*' ')' ! -name '*rescue*' | sort -V | tail -1))"

qemu_base_img = osp.realpath(f'../qemu_imgs/{qemu_base_img}')

sys.stdout.write(textwrap.dedent(f'''
	#!/bin/bash -e

	cd {os.getcwd()}

	home={         pw.pw_dir    }
	img={          img          }
	qemu_base_img={qemu_base_img}
	name={         name         }
	shell={        pw.pw_shell  }
	user={         pw.pw_name   }
	root={         root         }

	patches=$img-dir/patches

	chmod -R +w $img-dir 2>/dev/null || : ; rm -rf $img-dir ;

	mkdir -p $img-dir
	virt-copy-out -a $qemu_base_img /boot /lib/modules $img-dir
	chmod +w $img-dir/boot
	initrd={ initrd }
	vmlinuz={vmlinuz}
	version=${{vmlinuz#vmlinuz-}}
	mkdir -p $patches/lib/modules
	mv $img-dir/modules/$version $patches/lib/modules

	mkdir -p $patches/usr/sbin
	cat >$patches/usr/sbin/init <<-EOF
		#!/bin/sh -x
		mkdir -p /proc    ; mountpoint -q /proc    || mount -t proc     proc     /proc
		mkdir -p /sys     ; mountpoint -q /sys     || mount -t sysfs    sysfs    /sys
		mkdir -p /dev     ; mountpoint -q /dev     || mount -t devtmpfs devtmpfs /dev
		mkdir -p /dev/pts ; mountpoint -q /dev/pts || mount -t devpts   devpts   /dev/pts
		mkdir -p /dev/shm ; mountpoint -q /dev/shm || mount -t tmpfs    tmpfs    /dev/shm
		mkdir -p /run     ; mountpoint -q /run     || mount -t tmpfs    tmpfs    /run

		hostname \\$(cat /etc/hostname)

		cd $home
		export TERM=$TERM
		exec tini -- /sbin/runuser -u $user -- $shell -l
	EOF
	chmod +x $patches/usr/sbin/init

	mkdir -p $patches/etc
	echo $name >$patches/etc/hostname

	pwd=$(pwd)
	ppwd=$(dirname $pwd)
	clone=$patches/$pwd
	mkdir -p $patches$ppwd
	git clone . $patches$pwd
	git diff --cached --binary | git -C $patches$pwd apply --index
	git diff          --binary | git -C $patches$pwd apply

	mkdir -p $patches/$home
	(	cd $home
		for f in .profile .bashrc .dircolors .vimrc .vim/after ; do
			[ -e $f ] && {{ mkdir -p  $(dirname $pwd/$patches$home/$f) ; cp -a $f $pwd/$patches$home/$f ; }}
		done
	)

	virt-make-fs --format=qcow2 --type=ext4 --size=+8G $root $img-dir/root.qcow2
	tar c -C $patches . | virt-tar-in -a $img-dir/root.qcow2 - /

	mv $img-dir/boot/$initrd  $img-initrd.img
	mv $img-dir/root.qcow2    $img-root.qcow2
	mv $img-dir/boot/$vmlinuz $img-vmlinuz

	chmod -R +w $img-dir ; rm -rf $img-dir
''')[1:])

#		/sbin/modprobe 9pnet_virtio || echo cannot modprobe >&2
#		mount -t 9p -o trans=virtio,version=9p2000.L,nofail hosthome $home || echo cannot mount >&2

#	mkdir -p $img-dir/etc/systemd/system
#	cat >$img-dir/etc/systemd/system/home-$user.mount <<-EOF
#		[Unit]
#		Description=Mount 9p hosthome to $home
#		After=local-fs.target
#		[Mount]
#		What=hosthome
#		Where=$home
#		Type=9p
#		Options=trans=virtio,version=9p2000.L,nofail
#		[Install]
#		WantedBy=multi-user.target
#	EOF
#	mkdir -p $img-dir/etc/systemd/system/multi-user.target.wants
#	ln -s ../home-$user.mount $img-dir/etc/systemd/system/multi-user.target.wants/home-$user.mount
#	virt-copy-in  -a $img-dir/root.qcow $img-dir/etc/systemd /etc
