#!/bin/bash
# TEST Linux x86-64 only. Install into a fresh job-local directory.
set -euo pipefail
umask 077
test "$(uname -sm)" = 'Linux x86_64'
tools=$(mktemp -d "${RUNNER_TEMP:?}/TEST-tools.XXXXXXXX")
cd "$tools"
mkdir bin
download() {
  curl -q --proto '=https' --proto-redir '=https' -fsSL --max-time 180 --retry 2 "$2" -o "$1"
  printf '%s  %s\n' "$3" "$1" | sha256sum --check -
}
download foundry.tgz https://github.com/foundry-rs/foundry/releases/download/v1.10.1/foundry_v1.10.1_linux_amd64.tar.gz 577ba5548f74748c7e75bd324a98084b8812b1a34001b5c9527c832975ad06bc
tar -xzf foundry.tgz -C bin forge cast anvil
base=https://binaries.soliditylang.org/linux-amd64
download bin/solc-0.8.24 "$base/solc-linux-amd64-v0.8.24+commit.e11b9ed9" fb03a29a517452b9f12bcf459ef37d0a543765bb3bbc911e70a87d6a37c30d5f
download bin/solc-0.8.31 "$base/solc-linux-amd64-v0.8.31+commit.fd3a2265" aac9cd0116e9ae0cd3d8f64a8641381845dc9f12e2a52653de36fb619323e557
chmod 700 bin/solc-*
wheel=z3_solver-4.13.3.0-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl
download "$wheel" "https://files.pythonhosted.org/packages/b6/f2/036f6501d3a2835cd4a17fd67364cd56337a5183e20b063d3d8a005f7288/$wheel" 794843e4946ade1561e40a75ffc1163b45d36b493fd6cc269ad1d6a65bddb8e5
python3 -m venv env
env/bin/python -m pip --isolated install --no-cache-dir --no-index --no-deps "$wheel"
env/bin/z3 --version
bin/forge --version
bin/solc-0.8.24 --version
bin/solc-0.8.31 --version
printf '%s\n' "$tools/bin" "$tools/env/bin" >>"$GITHUB_PATH"
{
  echo "Z3PY=$tools/env/bin/python"
  echo "Z3=$tools/env/bin/z3"
  echo "SOLC=$tools/bin/solc-0.8.31"
  echo "FOUNDRY_SOLC=$tools/bin/solc-0.8.24"
  echo "FOUNDRY_OFFLINE=true"
  echo "FOUNDRY_DISABLE_REMOTE_LOOKUPS=1"
} >>"$GITHUB_ENV"
