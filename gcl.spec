%define _disable_lto 1

# Address randomization breaks gcl's memory management scheme
%undefine _hardened_build

# GCL wants to read uncompressed info files.  Turn off automatic compression.
%global __brp_compress %{_bindir}/true

# FASL file loads fail with an unexpected EOF error without this.  I do not yet
# know why.
%global __brp_strip_lto %{_bindir}/true

# Use of LTO leads to strange segfaults, reason as yet unknown.
%global _lto_cflags %{nil}

# Upstream prerelease number
%global prerel 102

%global rel 1

# define missing macro
%{?!%_emacs_bytecompile:%global _emacs_bytecompile /usr/bin/emacs -batch --no-init-file --no-site-file --eval '(progn (setq load-path (cons "." load-path)))' -f batch-byte-compile}
%{?!%_emacs_sitelispdir:%global _emacs_sitelispdir %{_datadir}/emacs/site-lisp}
%{?!%_emacs_sitestartdir:%global _emacs_sitestartdir %{_datadir}/emacs/site-lisp/site-start.d}

Summary:        GNU Common Lisp
Name:           gcl
Version:        2.7.1
Release:        1
Group:          Development/Languages
License:        GPL+ and LGPLv2+
URL:            https://www.gnu.org/software/gcl/
Source0:        https://ftp.gnu.org/pub/gnu/%{name}/%{name}-%{version}.tar.gz
Source1:        gcl.el

# 2.7.1 already contains the Debian 2.6.15pre point-release series.
# Those patches are against 2.6.14 and do not apply.

### Fedora patches
	
# This patch was last sent upstream on 29 Dec 2008.  It updates one source file
# from LaTeX 2.09 to LaTeX 2e, thereby eliminating LaTeX warnings about running
# in compatibility mode.
Patch500:       %{name}-2.6.11-latex.patch
# This patch was last sent upstream on 29 Dec 2008.  It adapts to texinfo 5.0.
Patch501:       %{name}-2.6.11-texinfo.patch
# This patch was last sent upstream on 29 Dec 2008.  It fixes a large number of
# compile- and run-time problems with the Emacs interface code.
Patch502:       %{name}-2.6.11-elisp.patch
# This is a Fedora-specific patch.  Do not delete C files produced from D files
# so they can be pulled into the debuginfo package.
Patch503:       %{name}-2.6.11-debuginfo.patch
# This patch was last sent upstream on 13 Oct 2009.  It fixes two bugs in the
# reading of PLT information.
Patch504:       %{name}-2.6.11-plt.patch
# Add a gnu_printf format attribute on oemsg.
Patch505:       %{name}-2.6.11-ellipsis.patch
# Turn address randomization off early.  GCL is linked with libtirpc, which is
# linked with libselinux, which has a static initializer that calls malloc()
# and free() on systems that do not have /sys/fs/selinux or /selinux mounted,
# or have them mounted read-only.
Patch506:       %{name}-2.6.12-libselinux.patch
# empty_relblock() has to grow the contiguous block before the next GBC.
Patch509:       %{name}-2.7.1-errata.patch
# protoize.h's bsearch prototype clashes with glibc's _Generic bsearch.
Patch510:       %{name}-2.7.1-bsearch.patch
# The lisp compiler takes the address of libc names that are macros.
Patch511:       %{name}-2.7.1-libc-symbols.patch

BuildRequires:	autoconf
BuildRequires:	automake
BuildRequires:	libtool-base
BuildRequires:	slibtool
BuildRequires:	make
BuildRequires:  binutils-devel
BuildRequires:  bzip2
BuildRequires:  gmp-devel
BuildRequires:  pkgconfig(libtirpc)
BuildRequires:  pkgconfig(readline)
BuildRequires:  pkgconfig(tcl)
BuildRequires:  pkgconfig(tk)
BuildRequires:  pkgconfig(xaw7)
BuildRequires:  util-linux
BuildRequires:  texlive
BuildRequires:	texlive-l3backend
BuildRequires:  texlive-texinfo
BuildRequires:	texlive-ec
BuildRequires:	texlive-amsfonts
BuildRequires:	texlive-cm-super
BuildRequires:	texlive-latex-bin
BuildRequires:	texlive-geometry
BuildRequires:	texlive-texlive-scripts
BuildRequires:	texlive-unicode-data
BuildRequires:  texinfo
#BuildRequires:  texinfo-tex
BuildRequires:  emacs-nox

Requires:       gcc
Requires:       util-linux
Requires:       which

%description
GCL is a Common Lisp currently compliant with the ANSI standard.  Lisp
compilation produces native code through the intermediary of the
system's C compiler, from which GCL derives efficient performance and
facile portability. Currently uses TCL/Tk as GUI.

%files
%{_bindir}/gcl
%{_libdir}/gcl-%{version}
%{_infodir}/*
%{_mandir}/man*/*
%doc readme readme.xgcl RELEASE* ChangeLog* faq doc
%doc gcl*.jpg gcl.ico gcl.png
%doc html/gcl-si html/gcl-tk
%license COPYING*

#--------------------------------------------------------------------

%package emacs
Summary:        Emacs mode for interacting with GCL
Group:          Development/Languages
Requires:       %{name} = %{EVRD}
Requires:       emacs %{?_emacs_version:>= %{_emacs_version}}
BuildArch:      noarch

%description emacs
Emacs mode for interacting with GCL

%files emacs
%doc elisp/readme
%{_emacs_sitelispdir}/gcl/
%{_emacs_sitestartdir}/*

#--------------------------------------------------------------------

%prep
%autosetup -p1

# configure.ac mentions LT_INIT only in a comment. The configure
# rebuild probe treats that as a request for slibtoolize, which
# installs a stub ltmain.sh. GCL does not use libtool.
sed -i 's/LT_INIT/libtool is not used/' configure.ac

# ASLR must be off for GCL's memory management.  gcl-2.6.12-libselinux.patch
# wraps the launcher and build recipes with setarch -RX; reinforce the
# installed launcher here in case the patch path drifts.
sed -i 's,^exec ,exec %{_bindir}/setarch -RX ,' bin/gcl.in
# Avoid double-wrapping if the patch already inserted setarch
sed -i 's,setarch -RX setarch -RX,setarch -RX,g' bin/gcl.in

# Ensure the frame pointer doesn't get added back
sed -i 's/"-fomit-frame-pointer"/""/' configure

# Silence warnings about the obsolescence of fgrep
sed -i 's/fgrep/grep -F/' configure.ac configure

# Get a version of texinfo.tex that works with the installed version of texinfo
cp -p %{_datadir}/texmf-dist/tex/texinfo/texinfo.tex .

# The archive is so full of spurious executable bits that we just remove them
# all here, then add back the ones that should exist
find . -type f -perm /0111 | xargs chmod a-x
chmod a+x config.guess config.sub configure install-sh compile missing
chmod a+x gcl-tk/gcltksrv.in xbin/* bin/gcl.in 2>/dev/null || :

%build
export CC=gcc
export CXX=g++

# SGC requires the frame pointer
export CFLAGS="%{optflags} -fno-omit-frame-pointer -fwrapv -fuse-ld=bfd" # -fuse-ld=bfd"
%configure \
	--enable-readline \
	--enable-ansi \
	--enable-dynsysgmp \
	--enable-xgcl \
  --enable-tclconfig=%{_libdir} \
	--enable-tkconfig=%{_libdir}
%make -j1

# Build gcl.info, which is needed for DESCRIBE to work properly
rm info/gcl.info
make -C info gcl.info

# dwdoc needs two extra LaTeX runs to resolve references.
# texlive-tlpkg's file trigger builds pdflatex.fmt, and it ignores
# fmtutil failures. Build the format here when that did not happen.
if [ ! -s /var/lib/texmf/web2c/pdftex/pdflatex.fmt ]; then
	/usr/lib/rpm/texlive-rebuild-formats
	/usr/bin/fmtutil-sys --cnffile /var/lib/texmf/web2c/fmtutil-installed.cnf --byfmt pdflatex
fi
# texlive-amsfonts and texlive-cm-super ship the Type 1 maps but no
# updmap.cfg.d fragments, so a fresh buildroot has no pdftex.map.
# pdflatex then tries to bitmap cmti12 and the EC text font tcrm1200.
if ! kpsewhich -progname=pdflatex pdftex.map >/dev/null 2>&1; then
	texmf="$PWD/.texmf-config"
	mkdir -p "$texmf/web2c" \
		"$texmf/fonts/map/pdftex/updmap" \
		"$texmf/fonts/map/dvips/updmap" \
		"$texmf/fonts/map/dvipdfmx/updmap"
	cat > "$texmf/web2c/updmap.cfg" <<'EOF'
Map euler.map
MixedMap cm.map
MixedMap cmextra.map
MixedMap cyrillic.map
MixedMap latxfont.map
MixedMap symbols.map
Map cm-super-t1.map
Map cm-super-ts1.map
EOF
	TEXMFSYSVAR="$texmf" TEXMFSYSCONFIG="$texmf" \
		updmap-sys --cnffile "$texmf/web2c/updmap.cfg" \
			--pdftexoutputdir "$texmf/fonts/map/pdftex/updmap" \
			--dvipsoutputdir "$texmf/fonts/map/dvips/updmap" \
			--dvipdfmxoutputdir "$texmf/fonts/map/dvipdfmx/updmap" \
			--nohash --force
	export TEXMFCONFIG="$texmf"
fi
cd xgcl-2
pdflatex dwdoc.tex
pdflatex dwdoc.tex
cd -

%install
%make_install

# Get rid of the parts that we don't want
rm -f $RPM_BUILD_ROOT%{_infodir}/dir
rm -rf $RPM_BUILD_ROOT%{_datadir}/doc
rm -rf $RPM_BUILD_ROOT%{_datadir}/emacs
rm -rf $RPM_BUILD_ROOT%{_libdir}/gcl-*/info

# Install the man page
mkdir -p $RPM_BUILD_ROOT%{_mandir}/man1
cp -pf man/man1/* $RPM_BUILD_ROOT%{_mandir}/man1

# makeinfo writes split Info files. The HTML manuals are separate
# output directories, packaged as documentation.
mkdir -p html
makeinfo --html -I info -I . --output=html/gcl-si info/gcl-si.texi
makeinfo --html -I info -I . --output=html/gcl-tk info/gcl-tk.texi

# Install and compile the Emacs code
mkdir -p $RPM_BUILD_ROOT%{_emacs_sitelispdir}/gcl
cp -pfr elisp/* $RPM_BUILD_ROOT%{_emacs_sitelispdir}/gcl
rm -f $RPM_BUILD_ROOT%{_emacs_sitelispdir}/gcl/makefile
rm -f $RPM_BUILD_ROOT%{_emacs_sitelispdir}/gcl/readme
mkdir -p $RPM_BUILD_ROOT%{_emacs_sitestartdir}
sed -e "s|%LISP_DIR%|%{_emacs_sitelispdir}|" %{SOURCE1} > $RPM_BUILD_ROOT%{_emacs_sitestartdir}/gcl.el
pushd $RPM_BUILD_ROOT%{_emacs_sitelispdir}/gcl
%{_emacs_bytecompile} *.el


popd

# Help the debuginfo generator
ln -s ../h/cmpinclude.h cmpnew/cmpinclude.h
ln -s ../h/cmpinclude.h lsp/cmpinclude.h
ln -s ../h/cmpinclude.h xgcl-2/cmpinclude.h

# The image has garbage strings containing RPM_BUILD_ROOT
export QA_SKIP_BUILD_ROOT=1

# Since we disabled brp-compress, manually compress the man page
gzip -9v $RPM_BUILD_ROOT%{_mandir}/man1/gcl.1

