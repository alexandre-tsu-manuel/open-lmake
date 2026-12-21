// This file is part of the open-lmake distribution (git@github.com:doliam-xtech/open-lmake.git)
// Copyright (c) 2023-2026 Doliam
// This program is free software: you can redistribute/modify under the terms of the GPL-v3 (https://www.gnu.org/licenses/gpl-3.0.html).
// This program is distributed WITHOUT ANY WARRANTY, without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.

#include "rpc_client.hh"

void VideoMode::operator>>(::string& os) const {
	switch (dark) {
		case No    : os << "light" ; break ;
		case Maybe : os << "file"  ; break ;
		case Yes   : os << "dark"  ; break ;
	}
	os << '-' ;
	if (title) os << "title"    ;
	else       os << "no-title" ;
}

void ReqOptions::operator>>(::string& os) const {       // START_OF_NO_COV
	/**/                os << "ReqOptions("           ;
	if (+startup_dir_s) os <<      startup_dir_s<<',' ;
	/**/                os <<      video_mode         ;
	if (+key          ) os << ','<<key                ;
	if (+mark         ) os << ','<<mark               ;
	if (+flags        ) os << ','<<flags              ;
	/**/                os << ')'                     ;
}                                                       // END_OF_NO_COV

void ReqRpcReq::operator>>(::string& os) const {                 // START_OF_NO_COV
	/**/                        os << "ReqRpcReq("<<proc       ;
	if (proc>=ReqProc::HasArgs) os << ','<<files<<','<<options ;
	/**/                        os << ')'                      ;
}                                                                // END_OF_NO_COV

void ReqRpcReply::operator>>(::string& os) const {     // START_OF_NO_COV
	using Proc = ReqRpcReplyProc ;
	os << "ReqRpcReply("<<proc ;
	switch (proc) {
		case Proc::None   :                    break ;
		case Proc::Status : os << rc         ; break ;
		case Proc::File   :
		case Proc::Stderr :
		case Proc::Stdout : os << ",T:"<<txt ; break ;
	DF}                                                // NO_COV
	os << ')' ;
}                                                      // END_OF_NO_COV
