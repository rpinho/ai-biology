# Defense-island guilt-by-association scan for uncharacterized (DUF) families

**Date:** 2026-12-23
**Lane:** `megaswarms_wave2_1223/bio_phage_defense_v2`
**Runtime:** ~6 min wall, all data pulled live from public NCBI / InterPro / Europe PMC APIs.

## TL;DR (honest headline)

This bounded scan **did not discover a novel anti-phage DUF family.** What it *did* do is
worth keeping:

1. **The method validates.** The single family that survives multiple-testing correction is
   **DUF262** (odds ratio ≈ 224, Fisher *p* = 2.2 × 10⁻¹¹, BH *q* = 7.4 × 10⁻⁹, seen near defense
   genes in **6 different genera**). DUF262 is the well-known **GmrSD/BREX-associated nuclease
   domain** — a *bona fide* anti-phage component (66 prior Europe PMC papers link it to phage
   defense). Recovering it as the #1 hit from a blind scan is a working positive control.
2. **The pipeline caught its own false positive.** An earlier run flagged **DUF808** as a novel,
   FDR-significant lead (*q* = 7 × 10⁻⁶, "only 2 papers ever"). Verification showed the entire
   signal was an artifact — see *False positive caught* below. It is **not** a discovery and is
   **not** in the final candidate list.
3. **No novel family passes the bar.** After tightening the anchor vocabulary and requiring
   presence in ≥2 genera, **0 of 6** enriched candidates are both FDR-significant *and*
   literature-novel. The sub-threshold leads are either not significant after correction or already
   described.

Over-claiming a hit here would have been the real failure. The deliverable is an honest null with a
validated, reusable pipeline.

## Method

Classic "guilt-by-association" / defense-island logic (Makarova 2011; Doron 2018): genes of unknown
function that **cluster next to known defense systems** across many genomes are candidate defense
components.

1. **Genomes (real).** 30 complete RefSeq bacterial chromosomes, phylogenetically diverse
   (Proteobacteria, Firmicutes, Actinobacteria, Bacteroidetes, Cyanobacteria, Thermotogae), listed
   in `results/genomes_manifest.tsv`. For each we pulled the **NCBI feature table** via EUtils
   (`efetch?db=nuccore&rettype=ft`) — one bounded call per genome, throttled to <3 req/s.
2. **Anchors.** Each CDS product is classified by curated regex vocabulary:
   - **Defense anchors** — RM, CRISPR-Cas, CBASS, Thoeris, Gabija + other clearly-named anti-phage
     systems (359 anchors total).
   - **Housekeeping anchors** — ribosomal proteins, gyrA/B, rpoB/C, aminoacyl-tRNA synthetases,
     dnaA, chaperones (3,048 anchors) — genome-dispersed, defense-poor controls.
   - **Candidate families** — any product carrying a `DUF####`/`UPF###` token.
3. **Neighborhoods.** A gene is "in a defense neighborhood" if its midpoint is within **5 kb** of
   any defense anchor (same genome); likewise for housekeeping. Genes in *both* are dropped
   (ambiguous), giving a clean two-group comparison.
4. **Enrichment.** Per DUF family *F*, a 2×2 table (F vs not-F) × (defense-nbhd vs hk-nbhd) →
   **Fisher exact two-sided *p*** and **odds ratio** (Haldane–Anscombe 0.5 correction on zero
   cells). All 332 tested families corrected with **Benjamini–Hochberg FDR**.
5. **Screening & novelty.** Top enriched families (OR>1, *p*<0.05, ≥2 genera) are:
   - looked up in **InterPro** (exact family-name match) for official annotation and defense
     keywords;
   - cross-checked against a small **DefenseFinder/PADLOC-known** Pfam blocklist and a
     former-DUF→characterised map;
   - queried in **Europe PMC** for existing phage-defense literature (a family already linked to
     defense is *not* a novel association).

Scripts: `scripts/fetch_genomes.py`, `scripts/scan_neighborhoods.py`,
`scripts/annotate_candidates.py`, `scripts/common.py`.
Data: `results/candidates.json` (final), `results/enrichment_raw.json` (all 332 families),
`results/scan_summary.json`, `results/ft/*.ft` (raw feature tables).

## Results

Totals: 30 genomes, 359 defense anchors, 3,048 housekeeping anchors, 1,458 genes in defense
neighborhoods, 15,440 in housekeeping neighborhoods, **332 uncharacterized families tested.**

| Family | OR | Fisher *p* | BH *q* | genomes | genera | Europe PMC (defense / total) | Verdict |
|--------|----:|-----------:|-------:|:-------:|:------:|:----------------------------:|---------|
| **DUF262** | 224 | 2.2e-11 | **7.4e-09** | 6 | 6 | 66 / 69 | **Known** — GmrSD/BREX nuclease (positive control ✓) |
| DUF1127 | 32 | 2.4e-03 | 0.31 | 4 | 2 | 24 / 38 | Not FDR-sig; well-studied |
| DUF4942 | 53 | 7.4e-03 | 0.31 | 2 | 2 | 5 / 7 | Not FDR-sig; literature-linked |
| DUF1852 | 53 | 7.4e-03 | 0.31 | 2 | 2 | 7 / 10 | Not FDR-sig; literature-linked |
| DUF3800 | 53 | 7.4e-03 | 0.31 | 2 | 2 | 13 / 17 | Not FDR-sig; retron/defense-linked |
| DUF4194 | 53 | 7.4e-03 | 0.31 | 2 | 2 | 3 / 3 | Not FDR-sig |

**Only DUF262 survives FDR, and it is already a known defense domain. No novel family passes.**

## False positive caught (why this run is trustworthy)

An intermediate run reported **DUF808** as the standout novel lead: *q* = 7 × 10⁻⁶, present near
defense anchors in 9 genomes, only 2 Europe PMC papers total (neither about defense). Before writing
it up, two checks were run:

- **Anchor sanity.** Every DUF808 "defense neighbor" was the protein **`DsrB`** — matched by the
  regex token `dsr[ab]` intended for the *Dsr* anti-phage system. But enterobacterial `dsrB` is an
  unrelated conserved core gene sitting next to `yedI` (DUF808); it is **not** the Dsr defense
  system. A name-only false match.
- **Phylogenetic independence.** All 8–9 "genomes" were Enterobacteriaceae carrying the *same*
  conserved `yedI`–`dsrB` locus — one ancestral locus counted ~8× as if independent.

Fixes applied and re-run: the ambiguous `dsr[ab]` token was removed from the defense vocabulary, and
a **≥2-distinct-genera** requirement was added to the candidate filter. DUF808 correctly disappears.
By contrast the DUF262 control spans 6 genera and is immune to both issues.

## Limitations (these bound the claim hard)

- **Annotation-anchored recall bias.** Anchors come from RefSeq *product names*, which label RM and
  CRISPR well but under-annotate CBASS/Thoeris/Gabija — exactly the loci where new DUFs hide. A real
  campaign must call defense systems with **DefenseFinder/PADLOC HMMs**, not keyword regex. Those
  tools were **not** installed/run here.
- **Family detection via product string**, not HMM profiles, so a DUF present under a different
  product name is missed.
- **Small, biased sample:** 30 chromosomes, Proteobacteria/Firmicutes-heavy. True defense-island
  mining uses thousands of genomes.
- **Statistics:** genes within overlapping anchor windows are not fully independent; the genus guard
  mitigates but does not eliminate phylogenetic correlation.
- **Screening is partial:** the DefenseFinder/PADLOC "known" blocklist is a short hand-curated set;
  InterPro keyword + Europe PMC counts complement it but are not a substitute for running the tools.
- **Co-location ≠ function.** Everything above is a hypothesis generator, not evidence of activity.

## What a real follow-up would do

1. Run **DefenseFinder + PADLOC** on a few thousand genomes to anchor on *actual* systems.
2. Detect candidate families with **Pfam/InterPro HMMs**, not product strings.
3. Use operon-aware, phylogeny-corrected co-occurrence statistics (e.g., per-genus collapse, or
   gene-tree/species-tree reconciliation).
4. For any survivor: AlphaFold structure, operon synteny maps, and ultimately a phage-challenge
   assay.

## Reproduce

```bash
python3 -I scripts/fetch_genomes.py        # ~45 s, 30 feature tables (cached on rerun)
python3 -I scripts/scan_neighborhoods.py   # local, ~5 s
python3 -I scripts/annotate_candidates.py  # ~30 s, InterPro + Europe PMC (throttled)
```
All network calls hit public endpoints only; no credentials, no personal data.
