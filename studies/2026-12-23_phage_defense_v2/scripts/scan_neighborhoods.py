#!/usr/bin/env python3
"""Guilt-by-association defense-island scan.

Pipeline (all local, on downloaded RefSeq feature tables):
  1. Parse each genome's CDS features -> (midpoint, strand, product).
  2. Classify each CDS as:
       - DEFENSE ANCHOR: product matches curated anti-phage vocabulary
         (RM / CRISPR-Cas / CBASS / Thoeris / Gabija + clear anti-phage terms);
       - HOUSEKEEPING ANCHOR: ribosomal proteins, gyrA/B, rpoB/C, aminoacyl-tRNA
         synthetases, dnaA (genome-dispersed, defense-poor controls);
       - DUF family member: product contains a 'DUF####' token (the
         uncharacterized-family candidates we score).
  3. For every CDS, flag whether its midpoint is within WINDOW bp of ANY defense
     anchor and/or of ANY housekeeping anchor (same genome only).
  4. Per DUF family F, build a 2x2 contingency table over genes that fall in a
     defense neighborhood XOR a housekeeping neighborhood (ambiguous genes in
     both are dropped), and compute Fisher-exact p + odds ratio for enrichment
     of F in defense vs housekeeping neighborhoods.

Honest limitations are recorded in the output and REPORT.md: anchors are limited
to RefSeq *annotation-labelled* defense genes (recall-biased toward RM/CRISPR),
and the genome sample is 30 chromosomes.
"""
import json
import math
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
FT_DIR = os.path.join(HERE, "..", "results", "ft")
RES = os.path.join(HERE, "..", "results")

WINDOW = 5000  # bp from anchor midpoint

# ---- curated vocabularies (lowercase substring / regex matching on product) ----
DEFENSE_PATTACTERNS = [
    # Restriction-modification
    r"restriction endonuclease", r"restriction enzyme", r"type i(?:i|ii)? restriction",
    r"\brestriction[- ]modification\b", r"\bhsd[rms]\b", r"specificity subunit",
    r"\bmrr\b", r"\bmcra\b", r"\bmcrbc?\b", r"modification methylase",
    # CRISPR-Cas
    r"crispr", r"\bcas[0-9]{1,2}\b", r"\bcse[0-9]\b", r"\bcsn[0-9]\b", r"\bcmr[0-9]\b",
    r"\bcsm[0-9]\b", r"\bcpf1\b", r"cas-?associated",
    # CBASS
    r"cyclic gmp-amp synthase", r"\bcgas\b", r"cd-?ntase", r"\bcbass\b",
    r"cyclic[- ]oligonucleotide", r"\bcap[2-9]\b", r"second messenger oligonucleotide",
    # Thoeris
    r"\bthoeris\b", r"\bthsa\b", r"\bthsb\b",
    # Gabija
    r"\bgabija\b", r"\bgaja\b", r"\bgajb\b",
    # Other clearly anti-phage
    r"abortive infection", r"\babi[a-z]?\b", r"anti-?phage", r"phage defen[cs]e",
    r"phage resistance", r"\bpglz\b", r"\bpglx\b", r"\bdnd[a-e]\b", r"\bpar[ab]\b.*defense",
    # NOTE: the bare "dsr[ab]" token was REMOVED: it false-matched the
    # unrelated enterobacterial gene 'DsrB' (a conserved core gene next to
    # yedI/DUF808), not the Dsr anti-phage system. Name-only disambiguation is
    # impossible, so we drop it rather than admit false anchors.
    r"retron", r"\bdruantia\b", r"\blamassu\b", r"\bzorya\b",
    r"\bwadjet\b", r"\bjetabc\b", r"\bhachiman\b", r"\bshedu\b", r"\bseptu\b",
    r"\bkiwa\b", r"\bnhi\b", r"\bbrex\b", r"\bdisarm\b",
]
DEFENSE_RE = re.compile("|".join(DEFENSE_PATTACTERNS), re.I)

HOUSEKEEPING_PATTERNS = [
    r"ribosomal protein", r"\bdna gyrase subunit [ab]\b", r"\bgyr[ab]\b",
    r"dna-directed rna polymerase subunit", r"\brpo[bc]\b",
    r"--trna ligase", r"aminoacyl-trna", r"-trna synthetase",
    r"\bdnaa\b", r"chromosomal replication initiator",
    r"translation elongation factor", r"\bef-tu\b", r"\bgroel\b", r"\bgroes\b",
    r"\bdnak\b", r"atp synthase subunit",
]
HK_RE = re.compile("|".join(HOUSEKEEPING_PATTERNS), re.I)

DUF_RE = re.compile(r"\bDUF(\d{1,5})\b")
# some products use "UPF####" (uncharacterized protein family) too
UPF_RE = re.compile(r"\bUPF(\d{3,4})\b")


def parse_ft(path):
    """Yield CDS dicts {mid,start,end,product} from an NCBI feature table."""
    cds = []
    cur = None
    with open(path, encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if line.startswith(">Feature"):
                continue
            raw = line.rstrip("\n")
            parts = raw.split("\t")
            # feature header: col0,col1 numeric-ish coords, col2 feature key
            if len(parts) >= 3 and parts[0] != "" and parts[2] != "":
                key = parts[2]
                if cur is not None:
                    cds.append(cur)
                    cur = None
                if key == "CDS":
                    a = _coord(parts[0]); b = _coord(parts[1])
                    if a is not None and b is not None:
                        s, e = min(a, b), max(a, b)
                        cur = {"start": s, "end": e, "mid": (s + e) // 2, "product": ""}
            elif cur is not None and len(parts) >= 5 and parts[3] == "product":
                cur["product"] = parts[4]
        if cur is not None:
            cds.append(cur)
    # keep only CDS that got a product (others are pseudo/partial continuations)
    return [c for c in cds if c["product"]]


def _coord(tok):
    tok = tok.replace("<", "").replace(">", "").strip()
    try:
        return int(tok)
    except ValueError:
        return None


def family_of(product):
    m = DUF_RE.search(product)
    if m:
        return "DUF" + m.group(1)
    m = UPF_RE.search(product)
    if m:
        return "UPF" + m.group(1)
    return None


def classify(product):
    is_def = bool(DEFENSE_RE.search(product))
    is_hk = bool(HK_RE.search(product))
    return is_def, is_hk


def near(mid, anchors):
    """True if mid within WINDOW of any anchor midpoint (anchors sorted)."""
    # linear scan is fine for a few thousand anchors per genome
    for am in anchors:
        if abs(am - mid) <= WINDOW:
            return True
    return False


def main():
    fts = sorted(f for f in os.listdir(FT_DIR) if f.endswith(".ft"))
    if not fts:
        print("No feature tables found; run fetch_genomes.py first.")
        return 1

    # per family: counts of genes in defense-only vs hk-only neighborhoods
    fam_def = defaultdict(int)   # a
    fam_hk = defaultdict(int)    # c
    tot_def_genes = 0            # genes in defense nbhd (XOR)
    tot_hk_genes = 0            # genes in hk nbhd (XOR)
    fam_genomes = defaultdict(set)
    fam_def_genera = defaultdict(set)  # genera where family is IN a defense nbhd
    fam_products = defaultdict(lambda: defaultdict(int))
    # accession -> genus (first token of organism name), for independence check
    genus = {}
    man_path = os.path.join(RES, "genomes_manifest.tsv")
    if os.path.exists(man_path):
        for ln in open(man_path).read().splitlines()[1:]:
            c = ln.split("\t")
            if len(c) >= 2:
                genus[c[0]] = c[1].split()[0]
    n_def_anchors = 0
    n_hk_anchors = 0
    per_genome = []

    for ftf in fts:
        acc = ftf[:-3]
        cds = parse_ft(os.path.join(FT_DIR, ftf))
        def_anchors = []
        hk_anchors = []
        for c in cds:
            d, h = classify(c["product"])
            if d:
                def_anchors.append(c["mid"])
            # a gene can be both a HK anchor and nothing else; defense wins priority
            if h and not d:
                hk_anchors.append(c["mid"])
        def_anchors.sort(); hk_anchors.sort()
        n_def_anchors += len(def_anchors)
        n_hk_anchors += len(hk_anchors)

        g_def_genes = g_hk_genes = 0
        for c in cds:
            # the anchor genes themselves are not candidates
            d, h = classify(c["product"])
            in_def = near(c["mid"], def_anchors)
            in_hk = near(c["mid"], hk_anchors)
            # XOR membership for a clean 2-group comparison
            if in_def and not in_hk:
                tot_def_genes += 1; g_def_genes += 1
                fam = family_of(c["product"])
                if fam and not d:
                    fam_def[fam] += 1
                    fam_genomes[fam].add(acc)
                    fam_def_genera[fam].add(genus.get(acc, acc))
                    fam_products[fam][c["product"]] += 1
            elif in_hk and not in_def:
                tot_hk_genes += 1; g_hk_genes += 1
                fam = family_of(c["product"])
                if fam and not d:
                    fam_hk[fam] += 1
                    fam_genomes[fam].add(acc)
                    fam_products[fam][c["product"]] += 1
        per_genome.append({"accession": acc, "n_cds": len(cds),
                           "defense_anchors": len(def_anchors),
                           "hk_anchors": len(hk_anchors),
                           "genes_in_defense_nbhd": g_def_genes,
                           "genes_in_hk_nbhd": g_hk_genes})
        print(f"{acc}: CDS={len(cds):5d} def_anchors={len(def_anchors):4d} "
              f"hk_anchors={len(hk_anchors):4d} defNbhd={g_def_genes:4d} hkNbhd={g_hk_genes:4d}")

    # ---- enrichment per family ----
    results = []
    all_fams = set(fam_def) | set(fam_hk)
    for fam in all_fams:
        a = fam_def[fam]
        c = fam_hk[fam]
        b = tot_def_genes - a
        d = tot_hk_genes - c
        if a + c == 0:
            continue
        orr = odds_ratio(a, b, c, d)
        p = fisher_two_sided(a, b, c, d)
        results.append({
            "family": fam,
            "in_defense_nbhd": a,
            "in_hk_nbhd": c,
            "defense_nbhd_total": tot_def_genes,
            "hk_nbhd_total": tot_hk_genes,
            "odds_ratio": orr,
            "fisher_p": p,
            "n_genomes": len(fam_genomes[fam]),
            "n_defense_genera": len(fam_def_genera[fam]),
            "defense_genera": sorted(fam_def_genera[fam]),
            "example_products": sorted(fam_products[fam],
                                       key=lambda k: -fam_products[fam][k])[:3],
        })

    # Benjamini-Hochberg FDR over all tested families
    results.sort(key=lambda r: r["fisher_p"])
    m = len(results)
    for i, r in enumerate(results, 1):
        r["bh_q"] = min(1.0, r["fisher_p"] * m / i)
    # enforce monotonicity of q-values
    qmin = 1.0
    for r in reversed(results):
        qmin = min(qmin, r["bh_q"])
        r["bh_q"] = qmin

    summary = {
        "genomes_scanned": len(fts),
        "window_bp": WINDOW,
        "total_defense_anchors": n_def_anchors,
        "total_hk_anchors": n_hk_anchors,
        "genes_in_defense_nbhd": tot_def_genes,
        "genes_in_hk_nbhd": tot_hk_genes,
        "families_tested": m,
        "per_genome": per_genome,
    }
    with open(os.path.join(RES, "scan_summary.json"), "w") as f:
        json.dump(summary, f, indent=2)
    with open(os.path.join(RES, "enrichment_raw.json"), "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nTested {m} uncharacterized families across {len(fts)} genomes.")
    print(f"Defense anchors={n_def_anchors}, HK anchors={n_hk_anchors}")
    print("Top 15 by Fisher p (enriched toward defense neighborhoods):")
    enr = [r for r in results if r["odds_ratio"] is None or r["odds_ratio"] > 1][:15]
    for r in enr:
        print(f"  {r['family']:9s} a={r['in_defense_nbhd']:3d} c={r['in_hk_nbhd']:3d} "
              f"OR={r['odds_ratio']} p={r['fisher_p']:.2e} q={r['bh_q']:.2e} "
              f"genomes={r['n_genomes']}")
    return 0


# ----------------- Fisher exact (stdlib) -----------------
def _lgamma(n):
    return math.lgamma(n + 1)


def _hyper_logp(a, b, c, d):
    # log prob of this exact table given fixed margins (hypergeometric)
    n = a + b + c + d
    return (_lgamma(a + b) + _lgamma(c + d) + _lgamma(a + c) + _lgamma(b + d)
            - _lgamma(n) - _lgamma(a) - _lgamma(b) - _lgamma(c) - _lgamma(d))


def fisher_two_sided(a, b, c, d):
    r1 = a + b
    r2 = c + d
    c1 = a + c
    n = a + b + c + d
    if r1 == 0 or r2 == 0 or c1 == 0 or (b + d) == 0:
        return 1.0
    p_obs = _hyper_logp(a, b, c, d)
    lo = max(0, c1 - r2)
    hi = min(r1, c1)
    tot = 0.0
    eps = 1e-7
    for x in range(lo, hi + 1):
        lp = _hyper_logp(x, r1 - x, c1 - x, r2 - (c1 - x))
        if lp <= p_obs + eps:
            tot += math.exp(lp)
    return min(1.0, tot)


def odds_ratio(a, b, c, d):
    if b == 0 or c == 0:
        # Haldane-Anscombe 0.5 correction for display; return float
        a2, b2, c2, d2 = a + 0.5, b + 0.5, c + 0.5, d + 0.5
        return round((a2 * d2) / (b2 * c2), 3)
    return round((a * d) / (b * c), 3)


if __name__ == "__main__":
    sys.exit(main())
