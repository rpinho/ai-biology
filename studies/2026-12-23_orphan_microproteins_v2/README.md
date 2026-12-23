# One conserved ORF merits follow-up in LCMT1-AS1

**One of 50 ORFs passed the strict computational screen. No new human microprotein was experimentally confirmed.** The 11-residue candidate shows evidence of purifying selection, and the searches found no paper characterizing its exact peptide. Neither that search nor sequence conservation establishes human translation, peptide stability, function or absolute priority.

The evidence was collected on 23 December 2026. [Survivor and query receipts](results/survivors.json) · [All 50 decisions](results/audit.tsv) · [Per-ORF searches and exclusions](results/audit.json)

## O21 · LCMT1-AS1

| Field | Result |
|---|---|
| Gene and transcript | ENSG00000260448.8, ENST00000563962.6 |
| GRCh38, one-based inclusive | [chr16:25,086,327–25,086,362](https://genome.ucsc.edu/cgi-bin/hgTracks?db=hg38&position=chr16%3A25086327-25086362), minus strand, including stop |
| BED interval | chr16 [25086326, 25086362) |
| Coding strand, 5′ to 3′ | `ATGATCGTCATGAGAAAGCTACACAGTATTAAGTAA` |
| Predicted peptide | **`MIVMRKLHSIK`**, 11 aa |
| PhyloCSF-Psi | 30.5, PCCR rank 1,060, covering 11 of 11 sense codons |
| Primary dN/dS | **0.13934** across 236 mammals including human, likelihood-ratio statistic 107.37, nominal p = 3.70 × 10⁻²⁵ |
| Other alignments | UCSC Cactus, 169 mammals, 0.13788. Ensembl EPO Extended, 14 mammals, 0.11854. |

The [live Ensembl overlap](https://rest.ensembl.org/overlap/region/human/16:25086327-25086362?feature=gene;feature=transcript;feature=exon;feature=cds;content-type=application/json) found the LCMT1-AS1 exon and the opposite-strand LINC02175 gene span, both annotated as lncRNA. No overlapping coding exon or pseudogene was found. The [UCSC reference bases](https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom=chr16;start=25086326;end=25086362) reproduce the peptide after reverse complementation.

**The exact human sequence occurred only in the human row** of the 236-species alignment. Of the other 235 rows, 131 matched 10 of 11 residues, 95 matched nine, and nine matched eight. The most frequent form was `MIVTRKLHSIK`. The inference concerns constraint on the aligned reading frame. Only ten internal codons informed the fit, and the PhyloCSF interval extends 30 bases upstream of the nominated start. The data leave the initiation site uncertain. No ribosome initiation or direct peptide detection was established.

## Selection and decisions

The original [screen provenance](results/source.json) records the input path and checksum. Of 3,387 records in `work/orfs_pccr.json`, 915 had no recorded failure and no overlap location label. I ranked these 10–99 aa ORFs by descending maximum in-frame regional PhyloCSF-Psi, then ascending PCCR rank, chromosome, blocks and strand. Psi is a regional score and can cover a fraction of an ORF. I checked all 50 scores against the original GENCODE v50 PCCR BED. The cutoff was 23.7. RREB1 (rank 2,808) won the last tie over MSI2 (15,942). All 50 peptide strings were distinct. Alternative transcripts producing different peptides were retained. No replacements were added after exclusions.

| Step | Remaining | Decision |
|---|---:|---|
| Top scores | 50 | 66 distinct genomic blocks. All 50 matched UCSC hg38 DNA and translated as expected. |
| Strict overlap | 4 | O21, O32, O46 and O47 |
| Selection | 2 | O46 had 11 usable species and dN/dS 0.358, p = 0.0122, above the multiple-testing cutoff. O47 had only two intact Multiz rows. |
| Novelty | **1** | O32 already had an exact OpenProt prediction, IP_571482. O21 remained. |

### Gate 1 · Both strands

Each spliced block, including terminal stop bases, was queried without a strand filter using [Ensembl REST](https://rest.ensembl.org/documentation/info/overlap_region) release 116 and UCSC NCBI RefSeq. I intersected returned features with the actual blocks, excluding intervening introns of the candidate. I rejected any coding-gene exon on either strand, including UTR-only exons, and pseudogene spans identified by biotype or description. The stricter UTR rule is an interpretation of the requested overlap exclusion. The [positive control](results/control.json) detected an opposite-strand LRRC28 CDS at a held-out LINC02244 ORF.

Of 50 records, seven cleared the initial strict check. The supplemental UCSC RefSeq Other and historical GENCODE pseudogene screens removed three more. These checks also covered the nine additional ORFs eligible under the narrower exon definition.

- O07 overlapped historical MRPS31P4. O15 overlapped [RefSeq pseudogene LOC102724191](https://api.genome.ucsc.edu/getData/track?track=ncbiRefSeqOther;genome=hg38;chrom=chr15;start=84485264;end=84485396).
- O39 had dN/dS 0.085 across 393 species. The current [NCBI CLUHP3 record](https://www.ncbi.nlm.nih.gov/gene/100132341) ends before the ORF and Ensembl labels the transcript as lncRNA. However, [GENCODE v29](https://api.genome.ucsc.edu/getData/track?track=wgEncodeGencodePseudoGeneV29;genome=hg38;chrom=chr16;start=31709495;end=31709558), v20 and v38 place the ORF inside a CLUHP3 pseudogene exon of the same ENST00000562354.2 transcript. I excluded it conservatively. [This paper](https://europepmc.org/articles/PMC10993429) also uses the older transcript label.
- Other exclusions include O02 at HERC2P2, O08 opposite TPTE2P3, and O19/O20 at BTNL12P. The BTNL12P description explicitly says pseudogene despite its lncRNA biotype. O04 intersects predicted RefSeq coding sequence in FAM118A.

**Sensitivity to the exon definition.** Allowing same-strand UTR-only exons while rejecting any CDS-bearing exon, opposite coding-gene exon or pseudogene leaves 13 after Gate 1. Two additional [LRFN1 uORFs](results/utr_sensitivity.json) then meet the selection and prior-art criteria, O41 (24 aa, dN/dS 0.334) and O42 (19 aa, 0.248). These share a start and are alternative forms at one locus. They are outside the strict survivor count. [Feature-level evidence](results/overlap.json) contains the initial checks. Supplemental pseudogene exclusions are in [the final audit](results/audit.json).

### Gate 2 · Vertebrate codon evolution

I queried [UCSC Multiz 470-way](https://api.genome.ucsc.edu/getData/track?track=multiz470way;genome=hg38;chrom=chr16;start=25086326;end=25086362), [UCSC Cactus 447-way](https://api.genome.ucsc.edu/getData/track?track=cactus447way;genome=hg38;chrom=chr16;start=25086326;end=25086362) and [Ensembl EPO Extended](https://rest.ensembl.org/alignment/region/human/16:25086327-25086362?method=EPO_EXTENDED;species_set_group=mammals;content-type=application/json). The counts refer to retained species, never the track size. Mammals are the vertebrate sample. The three alignments share taxa and evolutionary history, so their counts and tests cannot be pooled.

The Python pipeline reconstructed each ORF in transcript orientation. Multiz rows had to be unambiguous, continuous within blocks, ordered on a common sequence and strand across blocks, and preserve ATG, a terminal stop and an open frame. I kept at most one row per species, discarded frameshifting gap runs and masked affected codons for in-frame indels, requiring at least 80% of interior codons to remain. Such genomic projections cannot establish alternative splicing in another species.

The [Python likelihood model](scripts/model.py) uses 61 sense codons, a reversible Goldman–Yang one-ratio process, empirical F1×4 frequencies with one pseudocount per nucleotide and a pruned UCSC tree. A branch-length multiplier, transition bias and dN/dS were fitted. The start and stop were omitted. I compared the free fit to dN/dS fixed at 1 using a one-degree-of-freedom likelihood-ratio test, requiring at least 10 species, dN/dS below 1 and p < 0.001 (0.05/50). This is an analysis choice. The p-values are exploratory because PhyloCSF preselected the regions and filtering for intact ORFs can favor conservation. Multiple-testing correction does not remove ascertainment bias.

Across 50 candidates, 27 supported a primary fit, 11 passed that test, and 34 supported a fit in at least one alignment. **Sixteen lacked adequate intact rows across all three sources** and have no qualifying estimate. They were never credited with selection. Seven Ensembl blocks lacked EPO coverage. UCSC supplied both alignment tracks for all 66 blocks. The EPO check used ungapped rows and the first block's tree. Cactus used binomial matches to the UCSC 470-way tree. Secondary checks did not replace missing primary fits.

For O21, an ungapped sensitivity fit allowing disrupted start and stop boundaries and masking internal stops gave dN/dS 0.239 across 314 species. A [second optimization](results/optimizer_check.json) reproduced the primary estimate within 0.000001. [Primary alignments](results/alignments.json) · [O21 species and fits](results/fits/O21.json) · [Species names](results/taxa.json) · [Cactus](results/cactus.json) · [EPO](results/epo.json)

### Gate 3 · Prior art

All 50 exact peptide queries returned zero indexed hits in both Europe PMC and PubMed. I also searched host names and stable identifiers with ORF and micropeptide terminology. PubMed ESearch reported unindexed quoted phrases for peptide strings. These searches have limited visibility into figures, supplements and alternative names. Broad host searches were for triage, including 2,253 Europe PMC hits for the ambiguous term REST, of which only the first 500 records were saved. Detailed follow-up focused on candidates still eligible.

For O21, the [Europe PMC exact query](https://europepmc.org/search?query=%22MIVMRKLHSIK%22) and [PubMed exact query](https://pubmed.ncbi.nlm.nih.gov/?term=%22MIVMRKLHSIK%22) were supplemented by terminal fragments, the sequence without initiator methionine, coding DNA, transcript IDs, LCMT1-AS1, historical RP11-449H11.1 and the opposite-strand LINC02175. Three coordinate-query hits were unrelated papers whose PMIDs equaled the queried genomic numbers. The broader name and ID search yielded 22 Europe PMC records. I scanned 19 article XML files and three abstracts, including two preprints. None contained the peptide. The [stable-ID matches](results/papers.json) included [a Wilms tumor expression study](https://europepmc.org/articles/PMC8039786) and [a lung cancer study](https://europepmc.org/articles/PMC11787445). Both list the RNA in tables. [PMID 40386228](https://pubmed.ncbi.nlm.nih.gov/40386228/) investigated LCMT1-AS1 as an RNA. No characterization of this 11-mer was identified. [Search contexts and coverage](results/O21_literature.json)

The [UniProtKB human FASTA](https://rest.uniprot.org/uniprotkb/stream?format=fasta&includeIsoform=true&query=organism_id%3A9606&compressed=true) from release 2026_04 contained 42,560 Swiss-Prot and 306,643 TrEMBL sequences, including isoforms. No candidate matched a full protein or substring, even after removing the initiator methionine. [UniProt results and checksum](results/uniprot.json)

A separate comparison to the original full OpenProt prediction track found 18 exact stranded block matches, including O32. The original filter had checked only the mass-spectrometry subset of OpenProt. An exact prediction disqualifies a claim of an uncatalogued ORF here even without a characterization paper. [OpenProt records](results/openprot.json)

## Reproduction

Run `./reproduce.sh` in this workspace with the original source directory available. The script uses Python 3.12, the frozen dependencies, the cached API responses and the original PCCR, OpenProt and tree files. [Input selection](results/top50.json) stores all genomic blocks as zero-based half-open intervals in ascending genomic order. API records under `raw/` retain query URLs, timestamps, status and response data in compressed JSON. UniProt headers, its compressed FASTA, and retrieved article XML are saved separately. [Verification](scripts/verify.py) checks source scores, coverage, species counts and survivor evidence. A fresh search against later database releases can change these findings.
