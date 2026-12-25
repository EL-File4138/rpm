#!/bin/bash
# Run as a member of mock. To update, change upstream/toolrev in the spec,
# refresh the two trusted digests below and check the patch against that tag.
# For another build of the same upstream version, increment Release instead.
# The source RPM includes the toolchain and modules for offline rebuilding:
# mock -r centos-stream-9-x86_64 --rebuild results/tailscale-<version>.src.rpm
set -euo pipefail
if [[ $# == 2 && $1 == --srpm ]]; then
    output=$(realpath -m "$2")
elif (( $# )); then
    echo 'Usage: build.sh [--srpm OUTPUT_DIRECTORY]' >&2
    exit 2
fi
cd "$(dirname "$0")"
spec=$PWD/tailscale-kernel-peerapi.spec
version=$(awk '$2=="upstream" {print $3}' "$spec")
rev=$(awk '$2=="toolrev" {print $3}' "$spec")
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
sources=$work/sources
mkdir "$sources"
cp kernel-peerapi.patch "$sources/"
out=${output:-$PWD/results}
mkdir -p "$out"
cd "$sources"
src=tailscale-$version.tar.gz
curl -fLSs --retry 3 "https://github.com/tailscale/tailscale/archive/refs/tags/v$version.tar.gz" -o "$src"
curl -fLSs --retry 3 "https://github.com/tailscale/go/releases/download/build-$rev/linux-amd64.tar.gz" -o linux-amd64.tar.gz
sha256sum -c <<EOF
2d94275c1370e6cf1e759fb292ba2b9907cf96de53094b9af19b12ae52abc38e  $src
6bf82cdfc71598d1ef4babe8b37b478a2b2e0c4aff6a18e70b34d7e47860680e  linux-amd64.tar.gz
EOF
tar xf "$src" -C "$work"
tar xf linux-amd64.tar.gz -C "$work"
cd "$work/tailscale-$version"
test "$(cat go.toolchain.rev)" = "$rev"
patch --dry-run --batch --forward --fuzz=0 -p1 < "$sources/kernel-peerapi.patch"
GOWORK=off GOTOOLCHAIN=local CGO_ENABLED=0 "$work/go/bin/go" mod vendor
tar czf "$sources/tailscale-$version-vendor.tar.gz" vendor
cd "$work"
if [[ -n ${output:-} ]]; then
    rpmbuild -bs --define "_sourcedir $sources" --define "_srcrpmdir $out" "$spec"
    exit 0
fi
mock=(mock -r centos-stream-9-x86_64 --uniqueext=peerapi)
"${mock[@]}" --buildsrpm --spec "$spec" --sources "$sources" --resultdir "$work/srpm"
"${mock[@]}" --rebuild "$work"/srpm/*.src.rpm --resultdir "$out"
