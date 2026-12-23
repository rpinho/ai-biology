#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p raw results
if [ ! -x .venv/bin/python ]; then
    uv venv --python 3.12 .venv
    uv pip install -r requirements.txt
fi
source .venv/bin/activate
orig=$(PYTHONPATH=scripts python -c 'import fetch;print(fetch.orig)')
for f in hg38.470way.nh hg38.470way.scientificNames.nh; do
    if [ ! -s "raw/$f" ]; then cp "$orig/data/$f" raw/; fi
done
if [ ! -s raw/human.fa.gz ]; then
    curl -fsSL 'https://rest.uniprot.org/uniprotkb/stream?format=fasta&includeIsoform=true&query=organism_id%3A9606&compressed=true' -D raw/uniprot.headers -o raw/human.fa.gz
fi
gzip -t raw/human.fa.gz
python scripts/fetch.py
python scripts/fetch.py lit
for script in maf overlap align model validate epo cactus protein extra controls ncbi aliases papers history oldpseudo fulltext results; do
    python "scripts/$script.py"
done
python scripts/verify.py
