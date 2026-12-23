from fetch import *
import csv,collections
def result(n):return json.load(open('results/'+n+'.json'))
top=selection()
ov=result('overlap')
ep=result('epo')
cactus=result('cactus')
up=result('uniprot')
op=result('openprot')
check=result('optimizer_check')
def extra_ps(r):
    hits=[]
    if ov[r['id']]['cds_exon_pass']:
        for k,a,b in blocks(r):
            for tr in ['ncbiRefSeqOther']+['wgEncodeGencodePseudoGeneV'+str(v) for v in (20,29,38,43,46,49,50)]:
                d=read(tr+'_'+k)
                for x in d.get(tr,[]) or []:
                    if tr=='ncbiRefSeqOther':
                        if 'pseudo' not in x['geneBiotype'] and x.get('pseudo')!='true':continue
                        name=x['name']
                    else:name=x['name2']
                    hits.append(dict(name=name,receipt=str(path(tr+'_'+k)),block=k))
    return hits
def receipts(i):
    receipts={}
    for f in sorted(Path('raw').glob('*_'+i+'.json.gz')):
        key=f.name[:-8]
        if key[:3] not in ('pm_','ep_'):continue
        d=json.loads(gzip.decompress(f.read_bytes()))
        v=d['data']
        count=int(v['esearchresult']['count']) if key.startswith('pm_') else v['hitCount']
        receipts[key]=dict(hits=count,url=d['url'],utc=d['utc'],path=str(f))
    return receipts
def passed(d):return d.get('converged',False) and d['n']>=10 and d['omega']<1 and d['p']<.05/50
table=[];audit=[];surv=[];alt=[]
for r in top:
    i=r['id']
    g=ov[i]
    ps=extra_ps(r)
    g1=g['strict_pass'] and not ps
    narrow=g['cds_exon_pass'] and not ps
    fits=result('fits/'+i)
    d=fits['intact']
    en=ep[i].get('intact',{})
    c=cactus[i]['intact']
    g2=passed(d)
    if 'omega' in d:
        assert d['converged'] and d['n']>=10
        if i in check:assert abs(check[i]['omega']-d['omega'])<1e-4
    artifacts=receipts(i)
    exact=[k for k,x in op[i].items() if x['exact']]
    hits={tag:artifacts[tag+'_'+i]['hits'] for tag in ['ep_seq','pm_seq','ep_host','pm_host']}
    assert hits['ep_seq']==hits['pm_seq']==len(up['hits'][i])==0
    status='catalogued' if exact else 'no exact hit'
    if g2 and narrow and not exact:
        assert not any(artifacts[z+'_'+i]['hits'] for z in ('pm_peptide','ep_peptide'))
        assert all(x['peptide_found']==False for x in result('papers')[i])
        status='no characterization found'
    decision='exclude overlap' if not g1 else 'insufficient taxa' if d['n']<10 else 'selection unsupported' if not g2 else 'catalogued' if exact else 'screen survivor'
    info=dict(id=i,gene=r['gene'],psi=r['psi'],aa=r['naa'],gate1=g1,cds_bearing_only=narrow,overlaps='|'.join(g['reasons']+sorted(set(x['name'] for x in ps))),n=d['n'],omega=d.get('omega'),p=d.get('p'),gate2=g2,epo_n=en.get('n'),epo_omega=en.get('omega'),cactus_n=c['n'],cactus_omega=c.get('omega'),**hits,uniprot=len(up['hits'][i]),openprot='|'.join(exact),gate3_screen=status,decision=decision)
    table.append(info)
    audit.append(dict(**info,extra_pseudogene_evidence=ps,searches=artifacts))
    if g2 and narrow and not exact:
        item=dict(**r,assembly='GRCh38',blocks_format='0-based, half-open, includes stop',regions_1based_inclusive=['chr'+k for k,a,b in blocks(r)],
                  status='provisional computational screen survivor' if g1 else 'sensitivity only, overlaps a coding transcript UTR exon',
                  gate1=dict(strict_pass=g1,live_ensembl_release=read('release')['releases'],hits=g['hits'],pseudogene_hits=ps,receipts=[str(path(z+'_'+k)) for k,a,b in blocks(r) for z in ['overlap','dna','ref','ncbiRefSeqOther','wgEncodeGencodePseudoGeneV50']]),
                  gate2=dict(dN_dS=d['omega'],multiz470way=d,bonferroni_p=min(1,50*d['p']),sensitivity=fits['ungapped_sensitivity'],ensembl_epo_extended=en,cactus447way=c,species_file='results/fits/'+i+'.json',taxon_map='results/taxa.json',alignments='results/alignments.json'),
                  gate3=dict(interpretation='No exact peptide characterization located in the screened sources. No guarantee of global novelty or translation.',literature=artifacts,UniProt=dict(release='2026_04',matches=up['hits'][i],source=up['url'],counts=up['counts'],sha256=up['sha256']),openprot_exact=exact,stable_id_review='results/papers.json'))
        if i=='O21':
            item['gate3'].update(host_paper_review='results/O21_literature.json',host_stable_id_pmids=['33850811','39896887'])
            from Bio.Seq import Seq
            seq=result('alignments')[i]['full_length']
            item['gate2']['residue_matches_to_human_out_of_11']=collections.Counter(sum(x==y for x,y in zip(r['aa'],str(Seq(s).translate()))) for s in seq.values())
            item['caveats']=['Only ten internal codons. The human peptide string was unique among retained Multiz rows.','The scoring interval extends upstream of the human start.','Conserved sequence does not demonstrate initiation, endogenous peptide detection or function.']
        (surv if g1 else alt).append(item)
dump('results/survivors.json',surv)
dump('results/utr_sensitivity.json',alt)
dump('results/audit.json',audit)
with open('results/audit.tsv','w') as f:
    writer=csv.DictWriter(f,fieldnames=list(table[0]),delimiter='\t')
    writer.writeheader();writer.writerows(table)
stats=dict(n=len(top),blocks=len(set(k for r in top for k,a,b in blocks(r))),strict=sum(x['gate1'] for x in table),narrow=sum(x['cds_bearing_only'] for x in table),tested=sum(x['omega']!=None for x in table),epo_tested=sum(x['epo_omega']!=None for x in table),cactus_tested=sum(x['cactus_omega']!=None for x in table),tested_any=sum(x['omega']!=None or x['epo_omega']!=None or x['cactus_omega']!=None for x in table),g2=sum(x['gate2'] for x in table),openprot=sum(bool(x['openprot']) for x in table),decisions=collections.Counter(x['decision'] for x in table),lit=collections.Counter(x['scope'] for x in result('O21_literature')))
print(stats)
print([(x['id'],x['gene'],x['decision'],x['n']) for x in table if x['gate1']])
print('additional pseudogenes',[(x['id'],x['overlaps']) for x in audit if x['extra_pseudogene_evidence']])
print('strict', [x['id'] for x in surv],'UTR',[x['id'] for x in alt])
dump('results/counts.json',stats)
