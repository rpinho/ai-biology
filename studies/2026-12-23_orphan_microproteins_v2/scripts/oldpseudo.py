from fetch import *
def pseudohistory():
    for r in selection():
        if json.load(open('results/overlap.json'))[r['id']]['cds_exon_pass']:
            for k,a,b in blocks(r):
                for ver in (20,29,38,43,46,49,50):
                    tr='wgEncodeGencodePseudoGeneV'+str(ver)
                    yield tr+'_'+k,'https://api.genome.ucsc.edu/getData/track?track='+tr+f";genome=hg38;chrom={r['chrom']};start={a};end={b}"
with ThreadPoolExecutor(3) as pool:list(pool.map(get,pseudohistory()))
for key,u in pseudohistory():
    d=read(key);a,b=d['start'],d['end']
    for x in d.get(d['track'],[]) or []:
        if any(l<b and a<h for l,h in zip(*[map(int,x[tag].strip(',').split(',')) for tag in ('exonStarts','exonEnds')])):
            print(key,x['name'],x['name2'],x['cdsStart'],x['cdsEnd'])
