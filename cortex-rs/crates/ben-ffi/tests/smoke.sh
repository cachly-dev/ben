#!/usr/bin/env bash
# Builds the shared library and uses it from C, C++ and Python, and from C# if `dotnet` is installed.
# Needs: gcc, g++, python3.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd ../.. && cargo build --release --locked -p ben-ffi)
libs=$(cd ../../target/release && pwd)
lib=$libs/libben_ocdb.so
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT
flags=(-O1 -g -Wall -Wextra -Wpedantic -Werror -Iinclude -Iexamples/cpp)

gcc -std=c99 "${flags[@]}" -fsanitize=address,undefined tests/smoke.c -L"$libs" -lben_ocdb -Wl,-rpath,"$libs" -o "$out/c"
"$out/c"
# Unreal turns exceptions and RTTI off.
g++ -std=c++17 "${flags[@]}" -fno-exceptions -fno-rtti tests/smoke.cpp -L"$libs" -lben_ocdb -Wl,-rpath,"$libs" -o "$out/cpp"
"$out/cpp"
# Statically, as on iOS.
gcc -std=c99 "${flags[@]}" tests/smoke.c "$libs/libben_ocdb.a" -lpthread -ldl -lm -o "$out/static"
"$out/static" | tail -1
BEN_OCDB_LIB=$lib PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=examples/python python3 tests/smoke.py

echo "== the library exports only ben_* and imports nothing that reaches the network"
nm -D --defined-only "$lib" | awk '$3 !~ /^ben_/ { print "unexpected export: " $3; bad = 1 } END { exit bad }'
net='socket|connect|bind|listen|accept4?|send(to|msg)?|recv(from|msg)?|getaddrinfo|fork|exec[a-z]*|posix_spawnp?'
imports=$(nm -D --undefined-only "$lib")
grep -q malloc <<< "$imports" # nm really listed something
if grep -wE "$net" <<< "${imports//@/ }"; then
    echo "FAILED: the library can reach the network or start programs" >&2
    exit 1
fi

if command -v dotnet > /dev/null; then
    mkdir "$out/cs"
    cp tests/Smoke.cs examples/csharp/Ben.cs "$out/cs/"
    cat > "$out/cs/smoke.csproj" <<XML
<Project Sdk="Microsoft.NET.Sdk">
  <PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net8.0</TargetFramework><LangVersion>9.0</LangVersion></PropertyGroup>
</Project>
XML
    (cd "$out/cs" && DOTNET_CLI_TELEMETRY_OPTOUT=1 LD_LIBRARY_PATH=$libs dotnet run)
else
    echo "C#: skipped, no dotnet"
fi
echo "all ok"
