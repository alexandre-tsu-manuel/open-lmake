# This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
# Copyright (c) 2023-2026 Doliam
# This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
# This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

import os
import pwd
import sys
import textwrap

argv = sys.argv
pw   = pwd.getpwuid(os.geteuid())

if len(argv)!=4 : raise f'usage : {argv[0]} <descr.py> <img> <name>'
descr = argv[1]
img   = argv[2]
name  = argv[3]

cpu = 'host'
exec( open(descr).read() )

sys.stdout.write(textwrap.dedent(f'''
	#!/bin/bash -e

	cpu={ cpu                }
	home={pw.pw_dir          }
	img={ os.getcwd()+'/'+img}
	name={name               }

	qemu-system-x86_64 \\
		-enable-kvm                                                  \\
		-cpu        $cpu                                             \\
		-m          8G                                               \\
		-smp        4                                                \\
		-name       $name                                            \\
		-kernel     $img-vmlinuz                                     \\
		-initrd     $img-initrd.img                                  \\
		-append     "root=/dev/vda rw console=ttyS0 init=/sbin/init" \\
		-drive      file=$img-root.qcow2,if=virtio                   \\
		-nographic
''')[1:])
