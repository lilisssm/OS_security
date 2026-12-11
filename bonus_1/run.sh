#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
root=$(pwd -P)
mkdir -p results
out=$(mktemp -d "$root/results/run-XXXXXX")
echo "Результаты: $out"
cc=${CC:-clang}
prof=${PROFDATA:-llvm-profdata}
cov=${COV:-llvm-cov}
original=${GENHTML_ORIGINAL:-/usr/bin/genhtml}
export GENHTML_ORIGINAL="$original"
export LC_ALL=C TZ=UTC SOURCE_DATE_EPOCH=1704067200
command -v "$cc" >/dev/null
command -v "$cov" >/dev/null
command -v "$prof" >/dev/null
if [[ $(uname) == Linux ]]; then command -v addr2line >/dev/null; fi
if [[ ${1:-} != --collect-only && ! -x "$original" ]]; then
    echo "Установите пакет lcov (см. README.md)." >&2; exit 1
fi
"$cc" --version | head -n 1
date -u
for project in gumbo xxhash; do
    src="$root/examples/$project"
    dir="$out/$project"
    mkdir "$dir"
    case "$project" in
      gumbo) unit=ascii.c; inputs=(equal different equal) ;;
      xxhash) unit=library.c; inputs=("" "abcdefghijklmnopqrstuvwxyz0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ" "") ;;
    esac
    build=$(python3 -c 'import uuid; print(uuid.uuid4().hex)')
    "$cc" -std=c11 -g -DBB_BUILD="\"$build\"" -c runtime/bb.c -o "$dir/runtime.o"
    "$cc" -std=c11 -O0 -g -fprofile-instr-generate -fcoverage-mapping \
        -fsanitize-coverage-ignorelist=runtime/exclude.txt \
        -fsanitize-coverage=bb,no-prune,inline-bool-flag,pc-table \
        -c "$src/$unit" -o "$dir/library.o"
    "$cc" -std=c11 -c "$src/driver.c" -o "$dir/driver.o"
    link=()
    if [[ $(uname) == Linux ]]; then link+=(-no-pie); fi
    "$cc" ${link[@]+"${link[@]}"} -fprofile-instr-generate "$dir/"{runtime,driver,library}.o -o "$dir/demo"
    if [[ $(uname) == Darwin ]]; then dsymutil "$dir/demo"; fi
    for i in 0 1 2; do
        BB_OUT="$dir/$i.bb" LLVM_PROFILE_FILE="$dir/$i.profraw" "$dir/demo" "${inputs[i]}"
    done
    "$prof" merge -sparse "$dir/"*.profraw -o "$dir/all.profdata"
    "$cov" export "$dir/demo" -instr-profile="$dir/all.profdata" -format=lcov > "$dir/coverage.info"
    merge=(python3 tools/merge.py --exe "$dir/demo" --info "$dir/coverage.info")
    "${merge[@]}" --out "$dir/pair.json" "$dir/0.bb" "$dir/1.bb"
    "${merge[@]}" --out "$dir/bb_coverage.json" "$dir/"*.bb
    cmp "$dir/0.bb" "$dir/2.bb"
    cmp "$dir/pair.json" "$dir/bb_coverage.json"
    if [[ ${1:-} == --collect-only ]]; then continue; fi
    args=("$dir/coverage.info" --branch-coverage --function-coverage --no-sort --rc derive_function_end_line=0)
    clock=()
    if command -v faketime >/dev/null; then clock=(faketime "2024-01-01 00:00:00"); fi
    # Keep upstream arguments and Perl hash traversal reproducible for byte comparison.
    export PERL_HASH_SEED=0 PERL_PERTURB_KEYS=0
    report="$dir/report"
    ${clock[@]+"${clock[@]}"} "$original" "${args[@]}" -o "$report"
    mv "$report" "$dir/original"
    ${clock[@]+"${clock[@]}"} "$root/genhtml" "${args[@]}" -o "$report"
    mv "$report" "$dir/compat"
    diff -qr "$dir/original" "$dir/compat"
    ${clock[@]+"${clock[@]}"} "$root/genhtml" "${args[@]}" --bb-report "$dir/bb_coverage.json" -o "$dir/html"
    python3 tools/check.py "$dir"
done
if [[ ${1:-} != --collect-only ]]; then
    echo "PASS: оба проекта, четыре метрики, объединение и обратная совместимость."
fi
echo "Результаты: $out"
