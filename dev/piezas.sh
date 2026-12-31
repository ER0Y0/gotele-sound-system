#!/bin/bash
# piezas.sh windows|linux   downloads what is missing into data/piezas/<system> and checks that every piece is exactly the one written down
set -e
cd "$(dirname "$(readlink -f "$0")")/.."; D=data/piezas/$1; mkdir -p "$D"
while read -r sum url; do
  case $sum in \#*|"") continue;; esac
  f="$D/${url##*/}"
  [ -f "$f" ] || { echo "downloading ${url##*/}"; curl -fsSL --retry 3 -o "$f.part" "$url"; mv "$f.part" "$f"; }
  [ "$(sha256sum "$f" | cut -d" " -f1)" = "$sum" ] || { echo "$f is not the expected file. Delete it and try again." >&2; exit 1; }
done < "$1/piezas.txt"
for f in "$D"/*; do  # the packages take them by pattern: an old one could slip in
  grep -qF "/${f##*/}" "$1/piezas.txt" || { echo "$f is not in $1/piezas.txt. Take it out of there." >&2; exit 1; }
done
echo "$1: every piece is the expected one"
