#!/usr/bin/env python3
"""Screen & annotate the top enriched uncharacterized families.

For each top candidate (enriched toward defense neighborhoods):
  1. InterPro API lookup (Pfam/InterPro) -> official name, description, type,
     and whether InterPro already flags it as defense/phage/restriction/toxin
     related (i.e. NOT novel as an unknown function).
  2. Cross-check against a curated blocklist of Pfam families already catalogued
     by DefenseFinder / PADLOC as anti-phage components.
  3. Europe PMC literature query -> how many papers already connect the family
     to phage defense / anti-phage immunity (novelty gauge).

Writes results/candidates.json. Bounded: top N candidates x (~2 InterPro + 2
Europe PMC) calls, throttled.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import fetch_json, q  # noqa: E402

RES = os.path.join(HERE, "..", "results")
TOP_N = 25  # how many enriched families to annotate (bounds API calls)

# Pfam families already known as anti-phage components (DefenseFinder/PADLOC-ish,
# plus well-characterised former DUFs). Used to screen out "already known".
# This is a conservative, hand-curated set; InterPro description keywords catch more.
KNOWN_DEFENSE_PFAM = {
    # CBASS / cyclic-nucleotide signalling
    "PF18144", "PF18145",  # CD-NTase / SMODS
    # Thoeris
    "PF13676",  # TIR (ThsB-like) -- broad, flag as known-associated
    # Retrons / Abi
    "PF13304", "PF13245",
    # BREX / PglZ, Wadjet/JetABC (SMC), DISARM
    "PF09369",  # BrxA
    # Gabija (GajA is OLD-family nuclease; GajB helicase)
    "PF01935",
}
# former-DUF -> characterised defense names (for honest "no longer novel" notes)
FORMER_DUF_DEFENSE = {
    "DUF4297": "Hachiman HamA (characterised 2022)",
    "DUF4868": "component of several defense systems",
    "DUF2290": "CBASS-associated Cap (characterised)",
    "DUF1998": "helicase-associated, present in some defense ops",
    "DUF262": "GmrSD/BREX-adjacent nuclease domain",
    "DUF2384": "antitoxin-like",
}

DEFENSE_KW = re.compile(
    r"phage|anti-?viral|antivir|restriction|crispr|cas9|defen[cs]e|immun|"
    r"abortive|toxin|antitoxin|nuclease|retron|cbass|thoeris|gabija|brex|"
    r"disarm|argonaute|ppda|nucleotidyltransferase|tir domain", re.I)

INTERPRO = "https://www.ebi.ac.uk/interpro/api/entry/pfam/{pf}/"
# InterPro has a 'name search'; Pfam retired IDs are gone, so we also try the
# InterPro search endpoint by the DUF name text.
INTERPRO_SEARCH = ("https://www.ebi.ac.uk/interpro/api/entry/all/"
                   "?search={name}&page_size=5")
EPMC = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search"
        "?query={query}&format=json&pageSize=1")


def interpro_lookup(fam):
    """Return dict with interpro/pfam annotation for a 'DUF####'/'UPF###' family."""
    out = {"interpro_hit": False, "accession": None, "name": None,
           "type": None, "description_snippet": None,
           "interpro_flags_defense": False}
    # 1) try direct name search across all member DBs.
    # IMPORTANT: require an EXACT word-boundary family match so that e.g.
    # "DUF808" does NOT resolve to the superstring family "DUF8080", and
    # "DUF262" not to "DUF2626" (prefix-collision bug). \b already refuses a
    # match where another digit follows, since digits are word characters.
    fam_re = re.compile(r"\b" + re.escape(fam) + r"\b", re.I)
    data = fetch_json(INTERPRO_SEARCH.format(name=q(fam)))
    acc = None
    if data and data.get("results"):
        for r in data["results"]:
            md = r.get("metadata", {})
            nm = (md.get("name") or "")
            if fam_re.search(nm) or fam_re.search(str(md.get("accession", ""))):
                acc = md.get("accession")
                out.update(interpro_hit=True, accession=acc,
                           name=nm, type=md.get("type"),
                           source=md.get("source_database"))
                break
        # no fallback to results[0]: an inexact hit is worse than "unresolved"
    # 2) pull description text if we got a Pfam/InterPro accession
    if acc:
        src = out.get("source", "interpro")
        url = f"https://www.ebi.ac.uk/interpro/api/entry/{src}/{q(acc)}/"
        det = fetch_json(url)
        if det and det.get("metadata"):
            desc = det["metadata"].get("description") or []
            text = " ".join(x.get("text", "") if isinstance(x, dict) else str(x)
                            for x in desc) if isinstance(desc, list) else str(desc)
            text = re.sub(r"<[^>]+>", " ", text)
            out["description_snippet"] = text[:400].strip() or None
            blob = (text + " " + (out.get("name") or ""))
            out["interpro_flags_defense"] = bool(DEFENSE_KW.search(blob))
    return out


def epmc_count(query):
    data = fetch_json(EPMC.format(query=q(query)))
    if data and "hitCount" in data:
        return data["hitCount"]
    return None


def main():
    raw_path = os.path.join(RES, "enrichment_raw.json")
    if not os.path.exists(raw_path):
        print("Run scan_neighborhoods.py first.")
        return 1
    with open(raw_path) as f:
        results = json.load(f)

    # candidates: enriched toward defense (OR>1), p<0.05, AND present near
    # defense anchors in >=2 distinct GENERA (guards against a single conserved
    # locus in one lineage being counted many times as if independent).
    cands = [r for r in results
             if (r["odds_ratio"] or 0) > 1 and r.get("n_defense_genera", 0) >= 2
             and r["fisher_p"] < 0.05]
    cands = cands[:TOP_N]
    print(f"Annotating {len(cands)} enriched candidate families "
          f"(OR>1, >=2 genera, p<0.05)...")

    annotated = []
    for r in cands:
        fam = r["family"]
        ip = interpro_lookup(fam)
        # novelty: literature already linking this family to phage defense
        lit = epmc_count(f'"{fam}" AND (phage OR anti-phage OR "phage defense" '
                         f'OR immunity OR restriction)')
        lit_any = epmc_count(f'"{fam}"')
        known_pfam = ip.get("accession") in KNOWN_DEFENSE_PFAM
        former = FORMER_DUF_DEFENSE.get(fam)
        novel = not (ip.get("interpro_flags_defense") or known_pfam or former
                     or (lit is not None and lit >= 3))
        rec = {
            **r,
            "interpro": ip,
            "known_defense_pfam_blocklist": known_pfam,
            "former_duf_characterised": former,
            "europepmc_defense_hits": lit,
            "europepmc_total_hits": lit_any,
            "novel_association": novel,
        }
        annotated.append(rec)
        print(f"  {fam:9s} OR={r['odds_ratio']} p={r['fisher_p']:.1e} "
              f"q={r.get('bh_q'):.1e} genomes={r['n_genomes']} "
              f"genera={r.get('n_defense_genera')} "
              f"IP={ip.get('accession')} ipDefense={ip.get('interpro_flags_defense')} "
              f"PMC_def={lit} PMC_all={lit_any} NOVEL={novel}")

    annotated.sort(key=lambda r: (not r["novel_association"], r["fisher_p"]))
    out = {
        "method": "guilt-by-association defense-island neighborhood enrichment",
        "window_bp": 5000,
        "n_candidates_annotated": len(annotated),
        "n_novel": sum(1 for a in annotated if a["novel_association"]),
        "candidates": annotated,
    }
    with open(os.path.join(RES, "candidates.json"), "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nWrote results/candidates.json "
          f"({out['n_novel']}/{len(annotated)} flagged novel association).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
