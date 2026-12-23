#!/usr/bin/env python3
"""Download RefSeq feature tables (coords + product annotations) for a curated,
phylogenetically diverse set of complete bacterial chromosomes from NCBI EUtils.

Feature tables are lightweight text (~1-3 MB each) and give us gene coordinates
plus product names in one bounded call per genome. Throttled to <3 req/s.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import fetch  # noqa: E402

FT_DIR = os.path.join(HERE, "..", "results", "ft")

# 30 complete RefSeq chromosomes spanning diverse phyla, validated via esummary.
GENOMES = [
    ("NC_000913.3", "Escherichia coli K-12 MG1655"),
    ("NC_002695.2", "Escherichia coli O157:H7 Sakai"),
    ("NC_011353.1", "Escherichia coli O157:H7 EC4115"),
    ("NC_004337.2", "Shigella flexneri 2a 301"),
    ("NC_003198.1", "Salmonella Typhi CT18"),
    ("NC_016856.1", "Salmonella Typhimurium 14028"),
    ("NC_010067.1", "Salmonella arizonae"),
    ("NC_009792.1", "Citrobacter koseri BAA-895"),
    ("NC_013716.1", "Citrobacter rodentium ICC168"),
    ("NC_020260.1", "Cronobacter sakazakii SP291"),
    ("NC_004547.2", "Pectobacterium atrosepticum SCRI1043"),
    ("NC_002516.2", "Pseudomonas aeruginosa PAO1"),
    ("NC_002947.4", "Pseudomonas putida KT2440"),
    ("NC_017986.1", "Pseudomonas putida ND6"),
    ("NC_010611.1", "Acinetobacter baumannii ACICU"),
    ("NC_003112.2", "Neisseria meningitidis MC58"),
    ("NC_002505.1", "Vibrio cholerae N16961 chr I"),
    ("NC_002488.3", "Xylella fastidiosa 9a5c"),
    ("NC_002939.5", "Geobacter sulfurreducens PCA"),
    ("NC_000964.3", "Bacillus subtilis 168"),
    ("NC_002570.2", "Halalkalibacterium (Bacillus) halodurans C-125"),
    ("NC_003909.8", "Bacillus cereus ATCC 10987"),
    ("NC_007795.1", "Staphylococcus aureus NCTC 8325"),
    ("NC_003210.1", "Listeria monocytogenes EGD-e"),
    ("NC_009089.1", "Clostridioides difficile 630"),
    ("NC_003888.3", "Streptomyces coelicolor A3(2)"),
    ("NC_004663.1", "Bacteroides thetaiotaomicron VPI-5482"),
    ("NC_010729.1", "Porphyromonas gingivalis ATCC 33277"),
    ("NC_000911.1", "Synechocystis sp. PCC 6803"),
    ("NC_000853.1", "Thermotoga maritima MSB8"),
]

EUTILS = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
          "?db=nuccore&id={acc}&rettype=ft&retmode=text")


def main():
    os.makedirs(FT_DIR, exist_ok=True)
    ok = 0
    manifest = []
    for acc, name in GENOMES:
        out = os.path.join(FT_DIR, acc + ".ft")
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            print(f"[cache] {acc} {name}")
            ok += 1
            manifest.append((acc, name, "cached"))
            continue
        print(f"[get]   {acc} {name}")
        b = fetch(EUTILS.format(acc=acc))
        if b and b"\tgene" in b or (b and b"\tCDS" in b):
            with open(out, "wb") as f:
                f.write(b)
            ok += 1
            manifest.append((acc, name, "fetched"))
        else:
            print(f"  [skip] no feature content for {acc}")
            manifest.append((acc, name, "FAILED"))
    print(f"\nDownloaded/cached {ok}/{len(GENOMES)} genomes -> {FT_DIR}")
    with open(os.path.join(HERE, "..", "results", "genomes_manifest.tsv"), "w") as f:
        f.write("accession\torganism\tstatus\n")
        for acc, name, st in manifest:
            f.write(f"{acc}\t{name}\t{st}\n")
    return 0 if ok >= 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
