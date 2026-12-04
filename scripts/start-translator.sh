#!/usr/bin/env bash
set -euo pipefail

if curl --max-time 2 -fsS http://127.0.0.1:8785/v1/models 2>/dev/null |
  python3 -c 'import json,sys; sys.exit(not any(m.get("id")=="course-translator" for m in json.load(sys.stdin)["data"]))' 2>/dev/null; then
  exit 0
fi

cache="${COURSE_MODEL_DIR:-${RUNNER_TEMP:-/tmp}/agents-course-translator}"
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) target=ubuntu-x64; archive_sha=59087e9af2e630a53bc41949c297b69a34d8c2b5aa6b60e1aa1fe11804d0a76b ;;
  Darwin-arm64) target=macos-arm64; archive_sha=3eca6041c3a4e1a42c56136c34b88c55f5dc52028b8947f3e688548de1d7b1c9 ;;
  *) echo "This launcher supports Linux x86_64 and macOS arm64." >&2; exit 1 ;;
esac
mkdir -p "$cache"
download() {
  local url="$1" file="$2" sha="$3"
  if [[ -f "$file" ]] && echo "$sha  $file" | shasum -a 256 -c --status; then return; fi
  curl -fLsS --retry 3 "$url" -o "$file.part"
  echo "$sha  $file.part" | shasum -a 256 -c
  mv "$file.part" "$file"
}
download "https://github.com/ggml-org/llama.cpp/releases/download/b12977/llama-b12977-bin-$target.tar.gz" "$cache/llama-$target.tar.gz" "$archive_sha"
download 'https://huggingface.co/tencent/HY-MT1.5-1.8B-GGUF/resolve/265b2e615a7dc9b06c435dc878829ad99a512ba2/HY-MT1.5-1.8B-Q4_K_M.gguf' "$cache/hy-mt.gguf" 4383ac0c3c8e476de98ff979c2a3f069f8c4fb385e7860cf2d28da896cc477c7
mkdir -p "$cache/bin"
tar -xzf "$cache/llama-$target.tar.gz" -C "$cache/bin" --strip-components=1
"$cache/bin/llama-server" --model "$cache/hy-mt.gguf" --alias course-translator --host 127.0.0.1 --port 8785 --parallel 4 --ctx-size 32768 > "$cache/server.log" 2>&1 &
server_pid=$!
for _ in {1..120}; do
  if ! kill -0 "$server_pid" 2>/dev/null; then tail -25 "$cache/server.log"; exit 1; fi
  if curl -fsS http://127.0.0.1:8785/health >/dev/null 2>&1; then exit 0; fi
  sleep 1
done
tail -25 "$cache/server.log"
exit 1
