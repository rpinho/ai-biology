"""One-ratio, reversible Goldman-Yang codon model on UCSC's pruned tree.
Fit branch-length multiplier, transition bias and omega by maximum likelihood.
"""
import os
for var in ('OPENBLAS_NUM_THREADS','VECLIB_MAXIMUM_THREADS','OMP_NUM_THREADS'):os.environ[var]='1'
from align import *
import numpy as np
from scipy.optimize import minimize
from scipy.stats import chi2
from Bio.Data.CodonTable import standard_dna_table
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
AA=standard_dna_table.forward_table
codons=list(AA)
idx={c:i for i,c in enumerate(codons)}
def matrix(kappa,w,pi):
    q=pi[None,:]*np.where(trans,kappa,1.)*np.where(non,w,1.)*adj
    np.fill_diagonal(q,-q.sum(axis=1))
    return q/(-pi@q.diagonal())
adj,trans,non=np.zeros((3,61,61),bool)
for i,c in enumerate(codons):
    for j,d in enumerate(codons):
        dif=[a+b for a,b in zip(c,d) if a!=b]
        if len(dif)==1:
            adj[i,j]=True
            trans[i,j]=dif[0] in ('AG','GA','CT','TC')
            non[i,j]=AA[c]!=AA[d]
def topology(keys):
    """Retain all paths to sampled leaves, summing unary edges."""
    nodes=[]
    def visit(n):
        t=n.branch_length or 0
        if n.is_terminal():return (keys.index(n.name),t,0) if n.name in keys else None
        kids=[c for child in n.clades if (c:=visit(child))]
        if not kids:return None
        if len(kids)==1:
            i,b,h=kids[0]
            return i,b+t,h
        h=max(k[2] for k in kids)+1
        i=len(keys)+len(nodes)
        nodes.append((h,i,kids))
        return i,t,h
    root,_,ht=visit(tree.root)
    groups=[]
    for depth in range(1,ht+1):
        ns=[(i,kids) for h,i,kids in nodes if h==depth]
        dest,starts,src,bl=[],[],[],[]
        for i,kids in ns:
            dest.append(i);starts.append(len(src))
            for j,t,_ in kids: src.append(j);bl.append(t)
        groups.append(tuple(map(np.asarray,(dest,starts,src,bl))))
    return root,groups
def fit(seqs):
    keys=list(seqs)
    X=np.array([[idx.get(s[i:i+3],61) for i in range(3,len(s)-3,3)] for s in seqs.values()])
    patterns,counts=np.unique(X,axis=1,return_counts=True)
    variable=sum(len(set(row)-{61})>1 for row in X.T)
    info=dict(n=len(keys),variable_sites=variable,masked=int((X==61).sum()))
    if len(keys)<10 or not variable:return info
    root,groups=topology(keys)
    info['tree_length']=sum(float(g[3].sum()) for g in groups)
    bases=Counter(''.join(codons[c] for c in X.ravel() if c!=61))
    freq={a:(bases[a]+1)/(sum(bases.values())+4) for a in 'ACGT'}
    pi=np.array([np.prod([freq[a] for a in c]) for c in codons])
    pi/=pi.sum()
    sqrt=np.sqrt(pi)
    arr=np.empty((root+1,len(counts),61))
    arr[:len(keys)]=np.vstack((np.eye(61),np.ones(61)))[patterns]
    def nll(p):
        scale,kappa,w=np.exp(p if len(p)==3 else [*p,0.])
        q=matrix(kappa,w,pi)
        vals,U=np.linalg.eigh(sqrt[:,None]*q/sqrt[None,:])
        left=sqrt[:,None]*U
        right=(U/sqrt[:,None]).T
        correction=np.zeros(len(counts))
        for dest,starts,src,bl in groups:
            z=(arr[src]@left*np.exp((scale*bl[:,None])*vals)[:,None,:])@right
            v=np.multiply.reduceat(np.maximum(z,1e-300),starts,axis=0)
            norm=v.sum(axis=2)
            correction+=np.log(norm).sum(axis=0)
            arr[dest]=v/norm[:,:,None]
        return -float(counts@(np.log(arr[root]@pi)+correction))
    bounds=np.log([[.0001,50],[.1,30],[.0001,50]])
    def optim(start):
        return minimize(nll,start,bounds=bounds[:len(start)],method='L-BFGS-B',options={'eps':1e-5,'maxls':50,'ftol':1e-10})
    null=optim(np.log([1,2]))
    alt=min([optim([*null.x,0.]),optim(np.log([.6,2.,.25]))],key=lambda m:m.fun)
    scale,k,w=map(float,np.exp(alt.x))
    lr=max(0.,2*(null.fun-alt.fun))
    info.update(omega=w,kappa=k,scale=scale,logL=-alt.fun,logL_neutral=-null.fun,LR=lr,p=float(chi2.sf(lr,1)) if w<1 else 1.,converged=bool(null.success and alt.success),at_omega_limit=bool(w<.000101 or w>=49.99))
    return info
def project(d):
    full=d['full_length'].copy()
    for sp,pair in d['in_frame_indels'].items():
        s=pair['aligned'];ref=pair['reference']
        ix=[i for i,x in enumerate(ref) if x!='-']
        cod=[]
        for j in range(0,len(ix),3):
            a,b=ix[j],ix[j+2]
            x=s[a:b+1]
            cod.append(x if len(x)==3 and '-' not in x and len(s[:a].replace('-',''))%3==0 else 'NNN')
        if cod[0]=='ATG' and cod[-1] in ('TAA','TAG','TGA') and cod.count('NNN')<=.2*(len(cod)-2):full[sp]=''.join(cod)
    return full
def run(job):
    i,d=job
    full=project(d)
    res={'intact':fit(full),'species':list(full),'ungapped_sensitivity':fit(d['ungapped_all'])}
    dump('results/fits/'+i+'.json',res)
    print(i,[(x['n'],x.get('omega'),x.get('p')) for x in (res['intact'],res['ungapped_sensitivity'])],flush=True)
    return res
if __name__=='__main__':
    aln=json.load(open('results/alignments.json'))
    Path('results/fits').mkdir(exist_ok=True)
    with ProcessPoolExecutor(5) as pool:
        list(pool.map(run,aln.items()))
