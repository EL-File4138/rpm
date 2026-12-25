# Adapted from Fedora's tailscale.spec (1.104.4, vendoring and license files):
# https://src.fedoraproject.org/rpms/tailscale/raw/rawhide/f/tailscale.spec
# Upstream generates RPMs directly. Follow release/dist/unixpkgs/pkgs.go
# for daemon paths, dependencies, defaults, system units and scriptlets.
%global upstream 1.106.7
%global toolrev ee691292343f9e120054d09de48b27f42af2af6c
%global debug_package %{nil}

Name:           tailscale
Version:        %{upstream}.kernelbbr
Release:        1%{?dist}
Summary:        Tailscale with tunnel-bound Linux PeerAPI TCP and BBR
License:        BSD-3-Clause
URL:            https://github.com/tailscale/tailscale
Source0:        https://github.com/tailscale/tailscale/archive/refs/tags/v%{upstream}.tar.gz#/tailscale-%{upstream}.tar.gz
Source1:        https://github.com/tailscale/go/releases/download/build-%{toolrev}/linux-amd64.tar.gz
Source2:        tailscale-%{upstream}-vendor.tar.gz
Patch0:         kernel-peerapi.patch
ExclusiveArch:  x86_64
BuildRequires:  systemd-rpm-macros
BuildRequires:  patch
Requires:       iproute, iptables
Conflicts:      tailscale-relay
Obsoletes:      tailscale-relay
%{?systemd_requires}

%description
Tailscale uses Linux TCP for incoming PeerAPI connections when the listener
is bound to the tunnel and supports BBR. Other listeners retain netstack.

%prep
%autosetup -n tailscale-%{upstream} -p1 -a 2
tar xf %{SOURCE1}
test "$(cat go.toolchain.rev)" = '%{toolrev}'

%build
export PATH="$PWD/go/bin:$PATH" GOCACHE="$PWD/.cache" GOTOOLCHAIN=local CGO_ENABLED=0
go build -mod=vendor -trimpath -buildvcs=false -tags=osusergo,netgo \
    -ldflags '-s -w -X tailscale.com/version.shortStamp=%{upstream} -X tailscale.com/version.longStamp=%{upstream}-kernelbbr-%{release}' \
    -o bin/ ./cmd/tailscale ./cmd/tailscaled

%check
export PATH="$PWD/go/bin:$PATH" GOCACHE="$PWD/.cache" GOTOOLCHAIN=local CGO_ENABLED=0
go test -mod=vendor -trimpath -buildvcs=false -tags=osusergo,netgo \
    ./ipn/ipnlocal ./wgengine/netstack -run 'PeerAPI|ShouldProcessInbound|TestDrive'
bin/tailscaled --version | grep -F '%{upstream}-kernelbbr-'

%install
install -Dm755 bin/tailscale %{buildroot}%{_bindir}/tailscale
install -Dm755 bin/tailscaled %{buildroot}%{_sbindir}/tailscaled
install -Dm644 cmd/tailscaled/tailscaled.defaults %{buildroot}%{_sysconfdir}/default/tailscaled
install -Dm644 -t %{buildroot}%{_unitdir} cmd/tailscaled/{tailscaled.service,tailscale-online.target,tailscale-wait-online.service}
install -dm750 %{buildroot}%{_localstatedir}/cache/tailscale

%post -f release/rpm/rpm.postinst.sh

%preun -f release/rpm/rpm.prerm.sh

%postun -f release/rpm/rpm.postrm.sh

%files
%license LICENSE PATENTS licenses/tailscale.md
%{_bindir}/tailscale
%{_sbindir}/tailscaled
%config(noreplace) %{_sysconfdir}/default/tailscaled
%{_unitdir}/tailscaled.service
%{_unitdir}/tailscale-online.target
%{_unitdir}/tailscale-wait-online.service
%dir %{_localstatedir}/cache/tailscale
