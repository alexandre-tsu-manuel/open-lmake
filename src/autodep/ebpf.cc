// This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
// Copyright (c) 2023-2026 Doliam
// This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
// This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

// Job side of the ebpf autodep method.
// The kernel (ebpf.bpf.c) reports, for each syscall of the job accessing files of interest :
// - captures : resolved paths (relative to the repo or to a source dir) together with file info before the syscall modifies anything, and traversed symlinks with their target
// - an End event which closes them and carries the syscall number, its result and its args
// Here, we turn that into the same access reports as the other autodep methods do (cf. record.cc, the semantic of each syscall mirrors what is done there).
// Unlike them, we are not synchronous with the job : we may process an access long after it occurred, when files may have been modified, unlinked or renamed.
// So the rule is that we do not look at the disk : what must be known about files comes from the kernel.
// The exceptions are marked with DISK, they are all corner cases (failed syscalls for which the kernel resolved nothing and the error does not tell whether file exists).

#include <sys/stat.h>
#include <sys/wait.h>

#if HAS_32
	#include "world_32.h"
#endif

#include "app.hh"
#include "disk.hh"
#include "process.hh"
#include "time.hh"
#include "rpc_job_common.hh"

#include "record.hh"
#include "syscall_tab.hh"
#include "gather.hh"

#include "ebpf_client.hh"
#include "ebpf_event.h"
#include "syscall_tab.h"

#include "ebpf.hh"

#ifndef O_TMPFILE
	#define O_TMPFILE 0 // no check for O_TMPFILE if it does not exist
#endif

using namespace Disk       ;
using namespace Time       ;
using namespace EbpfDaemon ;

static constexpr ::array<::array<Comment,SyscallDescr::NSyscalls>,1+HAS_32> CommentTab = []() {
	::array<::array<Comment,SyscallDescr::NSyscalls>,1+HAS_32> tab = {} ;
	#define X(  name,kind,d1,p1,d2,p2,mod,flags,msk,nf) if ( long nr=MACRO_VAL(SYS_##name  ,-1L) ; nr>=0 ) tab[0][nr] = Comment::name ;
	#define X32(name,kind,d1,p1,d2,p2,mod,flags,msk,nf) if ( long nr=MACRO_VAL(SYS32_##name,-1L) ; nr>=0 ) tab[1][nr] = Comment::name ;
	EBPF_TRACKED_SYSCALLS(X)
	#if HAS_32
		EBPF_TRACKED_SYSCALLS(X32)
	#endif
	#undef X
	#undef X32
	return tab ;
}() ;

static Pdate _now(EbpfEventHdr const& hdr) {
	if (hdr.access.stamp_ns) return Pdate( New , hdr.access.stamp_ns ) ;
	else                     return        New                         ;
} ;

FileInfo AutodepEbpf::Consumer::_mk_info( EbpfEventHdr const& hdr , ::string const& file ) {
	FileTag tag ;
	switch (hdr.file_kind) {
		case EBPF_FILE_UNKNOWN : SWEAR( hdr.flags&EBPF_F_STOPPED , hdr.syscall,hdr.flags,file ) ; return {file} ; // must stop job to access file, else file could have changed since access
		case EBPF_FILE_EXIST   : tag = FileTag::Reg                                    ;          break         ; // XXX : find a better way to represent existing files
		case EBPF_FILE_NO_FILE : tag = FileTag::None                                   ;          break         ;
		case EBPF_FILE_DIR     : tag = FileTag::Dir                                    ;          break         ;
		case EBPF_FILE_LNK     : tag = FileTag::Lnk                                    ;          break         ;
		case EBPF_FILE_REG     : tag = hdr.access.size ? FileTag::Reg : FileTag::Empty ;          break         ;
		case EBPF_FILE_EXE     : tag = FileTag::Exe                                    ;          break         ;
	DF}
	return { hdr.access.size , {New,hdr.access.mtime_ns,tag} } ;
}

::pair_s<bool/*in_repo*/> AutodepEbpf::Consumer::_mk_real( ThreadCtx const& ctx , EbpfEventHdr const& hdr , ::string const& path ) {
	if (hdr.root_id<EBPF_ROOT_ID_REPORT) return { {} , false/*in_repo*/ } ;                                                          // when we implement dir rename, we will have to handle these cases
	::string file = path ;
	FileLoc  loc  ;
	//
	if ( !(hdr.flags&EBPF_F_DEP_ALL) && hdr.flags&EBPF_F_NO_FOLLOW ) {                                                               // we must check if dir is a symlink
		if (!file) return { {} , false/*in_repo*/ } ;
		file = dir_name_s(file) ;
		if (!file) {
			if ( hdr.kind==EBPF_READDIR && hdr.root_id==EBPF_ROOT_ID_REPO ) return { "." , true /*in_repo*/ } ;
			else                                                            return { {}  , false/*.      */ } ;
		}
		file << rm_slash ;
	}
	switch (hdr.root_id) {
		case EBPF_ROOT_ID_ABS :
			if (!file) return { {} , false/*in_repo*/ } ;
		break ;
		case EBPF_ROOT_ID_REPO :
			if      (+file                 ) file = path.substr(1) ;
			else if (hdr.kind==EBPF_READDIR) return { "." , true /*in_repo*/ } ;
			else                             return { {}  , false/*.      */ } ;
		break ;
		default :
			EbpfRootId i = hdr.root_id-EBPF_ROOT_ID_SRC_DIR ;
			SWEAR( i<_rpe.src_dirs_s.size() , hdr.root_id,_rpe.src_dirs_s.size() ) ;
			if      ( +file || hdr.kind==EBPF_READDIR ) file = cat(_rpe.src_dirs_s[i],substr_view(file,1)) ;                         // ignore initial / of file
			if      ( +file                           ) {}
			else if ( hdr.kind==EBPF_READDIR          ) return { file , false/*in_repo*/ } ;
			else                                        return { {}   , false/*.      */ } ;
	}
	//
	if (hdr.flags&EBPF_F_SEEN_LNK) {
		_rp.tid = ctx.tid ;
		RealPath::SolveReport sr = _rp.solve( file , hdr.flags&EBPF_F_NO_FOLLOW ) ;
		file = ::move(sr.real    ) ;
		loc  =        sr.file_loc  ;
	} else {
		if (!(hdr.flags&EBPF_F_CANON)) file = mk_canon(file) ;
		switch (hdr.root_id) {
			case EBPF_ROOT_ID_ABS  : tie(file,loc) = _rpe.file_loc(file) ; break ;
			case EBPF_ROOT_ID_REPO : return { file , true /*in_repo*/ } ;
			default                : return { file , false/*.      */ } ;
		}
	}
	if (loc<=FileLoc::Dep) return { file , loc==FileLoc::Repo } ;
	else                   return { {}   , false              } ;
}

void AutodepEbpf::Consumer::init(Gather& g) {
	_gather = &g                      ;
	_rpe    = Record::s_autodep_env() ; _rpe.file_sync = FileSync::None ;
	_rp     = RealPath(_rpe)          ;
}

void AutodepEbpf::Consumer::_handle_hdr( ThreadCtx const& ctx , EbpfEventHdr const& hdr , ::string const& path , bool is_dst ) {
	::pair_s<bool/*in_repo*/> real_lcl = _mk_real( ctx , hdr , path           )                   ; if (!real_lcl.first) return ;
	FileInfo                  fi       = _mk_info(       hdr , real_lcl.first )                   ;
	AccessDigest              ad       ;
	Comment                   c        = CommentTab[bool(hdr.syscall&0x8000)][hdr.syscall&0x7fff] ;
	CommentExts               ces      ;
	if (real_lcl.second) {
		switch (hdr.kind) {
			case EBPF_RENAME   :
			case EBPF_EXCHANGE : throw_if( fi.tag()==FileTag::Dir , "moving dir ",real_lcl.first," not implemented yet" ) ; break ;
			default            : ;
		}
		if (hdr.flags&EBPF_F_OK)
			switch (hdr.kind) {
				case EBPF_LINK     : ad.write = No|is_dst ; break ;
				case EBPF_RENAME   :
				case EBPF_EXCHANGE :
				case EBPF_WRITE    :
				case EBPF_UNLINK   : ad.write = Yes       ; break ;
			DN}
	}
	switch (hdr.kind) {
		case EBPF_PATH_RES : ces         |= CommentExt::Link ; break ;
		case EBPF_EXEC     :                                   break ;   // XXX : process all open files if !ok as they may not be all reported
		case EBPF_READDIR  : ad.read_dir  = true             ; break ;
		default : ;
	}
	if (hdr.flags&EBPF_F_NO_FOLLOW) ces |= CommentExt::NoFollow ;
	if (hdr.flags&EBPF_F_DEP_ALL) {
		if (  hdr.flags&EBPF_F_DEP_LNK   ) ad.accesses |= Access::Lnk  ;
		if (  hdr.flags&EBPF_F_DEP_REG   ) ad.accesses |= Access::Reg  ;
		if (  hdr.flags&EBPF_F_DEP_STAT  ) ad.accesses |= Access::Stat ;
		if (!(hdr.flags&EBPF_F_NO_FOLLOW)) ad.accesses |= Access::Lnk  ; // we must follow link if it is one
	} else {
		ad.accesses |= Access::Lnk ;                                     // for path resolution, if no_follow, file is actually the dir of the actually accessed file
	}
	_gather->new_access( _now(hdr) , ::move(real_lcl.first) , ad , fi , Yes/*late*/ , c , ces ) ;
}

void AutodepEbpf::Consumer::handle_event( ThreadCtx const& ctx , EbpfEventHdr const& hdr , ::string const& path ) {
	SWEAR( hdr.kind>=EBPF_HAS_DATA , hdr.kind ) ;
	throw_if( hdr.kind==EBPF_PANIC , path ) ; //!                        is_dst
	if (hdr.kind>=EBPF_2) _handle_hdr( ctx , ctx.dst_hdr , ctx.dst_path , true  ) ;
	/**/                  _handle_hdr( ctx , hdr         , path         , false ) ;
}

// runs in the child, just before execve
// /!\ this function must be malloc free as malloc takes a lock that may be held by another thread at the time process is cloned
int/*rc*/ AutodepEbpf::s_prepare_child(void*) {
	RingBufBase::s_start_job() ;
	return 0 ;
}

void AutodepEbpf::init(Gather& gather) {
	for( [[maybe_unused]] int _ : iota(3) ) {
		if (ring_buf.connect_to_daemon()) goto Connected ;
		Child ebpfd {
			.as_session = true
		,	.cmd_line   = { *g_lmake_root_s+"_bin/lmake_ebpfd" , "lmake" }
		,	.stdout     = Child::PipeFd
		} ;
		ebpfd.spawn() ;
		::string reply = ebpfd.stdout.read() ;
		switch (reply[0]) {
			case '0' : ebpfd.wait     () ; break                                             ; // daemon is already running, wait for this new one that will terminate shortly
			case '1' : ebpfd.mk_daemon() ; break                                             ; // daemon has started       , let it live its daemon life
			default  : ebpfd.wait     () ; throw cat("malformed ebpf daemon reply : ",reply) ;
		}
	}
	throw "cannot connect to nor launch daemon"s ;
Connected :
	AutodepEnv const& ade = Record::s_autodep_env() ;
	//
	::vmap_s<bool/*add_uphill*/> abs_src_dirs_s ; abs_src_dirs_s.reserve(ade.src_dirs_s.size()) ;
	for( ::string const& sd_s : ade.src_dirs_s ) abs_src_dirs_s.emplace_back(mk_glb(sd_s,ade.repo_root_s),true/*add_uphill*/) ;
	//
	// detect if a source dir lies within another one, in which case we must not add uphill dirs as super-dir, as they lie within englobing source dir
	::sort( abs_src_dirs_s , [](::pair_s<bool> const& a,::pair_s<bool> const& b) { return a.first.size()<b.first.size() ; } ) ; // sort by size to simplify prefix detection
	for( size_t i : iota(abs_src_dirs_s.size()) )
		for( size_t j : iota(i) )
			if (abs_src_dirs_s[i].first.starts_with(abs_src_dirs_s[j].first)) {                                                 // i lies within j, disable uphill dirs for i
				abs_src_dirs_s[i].second = false ;
				break ;
			}
	//
	// detect if repo lies within a source dir, in which case we must not add uphill dirs as super-dir, as they lie within said source dir
	bool add_uphill_repo = true ;
	for( ::pair_s<bool/*add_uphill*/> const& sd_au : abs_src_dirs_s )
		if (ade.repo_root_s.starts_with(sd_au.first)) {                                                                         // repo lies within sd, disable uphill dirs for repo
			add_uphill_repo = false ;
			break ;
		}
	//
	ring_buf.readdir_ok = ade.readdir_ok ;
	ring_buf.init() ;
	ring_buf.consumer.init(gather) ;
	/**/                                          RingBufBase::s_add_root(  EBPF_ROOT_ID_REPO      , ade.repo_root_s                  , add_uphill_repo          ) ;
	/**/                                          RingBufBase::s_add_root(  EBPF_ROOT_ID_EXTERN    , ade.repo_root_s+PrivateAdminDirS                            ) ;
	/**/                                          RingBufBase::s_add_root(  EBPF_ROOT_ID_EXTERN    , ade.tmp_dir_s                                               ) ;
	for( size_t i : iota(abs_src_dirs_s.size()) ) RingBufBase::s_add_root( +EBPF_ROOT_ID_SRC_DIR+i , abs_src_dirs_s[i].first          , abs_src_dirs_s[i].second ) ;
}
