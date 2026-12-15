#!/usr/bin/env bash
# Installs the toolchain for the Regal Fortran demo pipeline (Debian/Ubuntu).
set -euo pipefail
SUDO=""; [ "$(id -u)" -ne 0 ] && SUDO="sudo"
$SUDO apt-get update -y
$SUDO apt-get install -y gfortran gcc python3-pip wget ca-certificates
# gcov ships with gcc
if ! command -v dotnet >/dev/null || ! dotnet --version | grep -q '^8\.'; then
  . /etc/os-release
  wget -q "https://packages.microsoft.com/config/${ID}/${VERSION_ID}/packages-microsoft-prod.deb" -O /tmp/packages-microsoft-prod.deb
  $SUDO dpkg -i /tmp/packages-microsoft-prod.deb
  $SUDO apt-get update -y
  $SUDO apt-get install -y dotnet-sdk-8.0
fi
pip install pytest || pip install --break-system-packages pytest
gfortran --version | head -1
gcov --version | head -1
dotnet --version
python3 -m pytest --version
