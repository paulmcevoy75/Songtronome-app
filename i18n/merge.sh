#!/bin/sh
# join parts/<lang>.<chunk>.txt into <lang>.txt
cd "$(dirname "$0")"
for l in $(ls parts | sed 's/\..*//' | sort -u); do cat parts/$l.*.txt | grep -v '^\s*$' | sort -n > $l.txt; done
