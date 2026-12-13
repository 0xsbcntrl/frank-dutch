#!/usr/bin/env bash
# Rebuild the approved pilot derivatives offline; never write into the source tree.
set -euo pipefail
cd "$(dirname "$0")/.."
mode=${1:-}
case "$mode" in
  --check) work=$(mktemp -d); trap 'rm -rf "$work"' EXIT ;;
  --output) mkdir -- "${2:?provide a new output directory}"; work=$(cd "$2" && pwd) ;;
  *) echo "Usage: $0 --check | --output NEW_DIRECTORY" >&2; exit 2 ;;
esac
python=${PYTHON:-python3}
hugo=${HUGO:-hugo}
mkdir "$work/release-data"
out=$work/release-data
# Override only the collection fixture, using the same exclusions as production.
config=hugo.toml,config/production/hugo.toml
"$hugo" --environment collection --config "$config" --panicOnWarning --destination "$work/collection"
"$python" scripts/build-word-examples.py --site "$work/collection" --output "$out/word-examples.json"
localize=(scripts/build-pt-br.py --published-only --catalog "$out/word-examples.json")
"$python" "${localize[@]}" --collect "$work/pt-br-keys.json"
"$python" "${localize[@]}" --output "$work/content-pt-br" --glosses-output "$out/pt-br-glosses.json" --copy-output "$work/pt-br-copy.json"
# Compare the checked-in pages before using them in the rebuilt bilingual collection.
while IFS= read -r -d '' file; do
  diff -u "fixtures/fd-03/content-pt-br/${file#"$work/content-pt-br/"}" "$file"
done < <(find "$work/content-pt-br" -type f -name '*.md' -print0)
diff -u data/pt-br-copy.json "$work/pt-br-copy.json"
"$hugo" --environment collection --config "$config" --panicOnWarning --destination "$work/bilingual"
"$python" scripts/build-pronunciations.py --site "$work/bilingual" --catalog "$out/word-examples.json" --only-used --build --output "$out/dutch-readings.mjs"
"$python" scripts/generate-audio.py --site "$work/bilingual" --catalog "$out/word-examples.json" --offline --seed-bundle fixtures/fd-15/audio --output "$out/audio"
"$python" scripts/build-passages.py --site "$work/bilingual" --output fixtures/fd-08/audio/passages --check
if [[ "$mode" == --check ]]; then
  diff -rq -x published-files.txt release-data "$out"
else
  printf '\nDerived files are ready for review in %s\n' "$out"
fi
