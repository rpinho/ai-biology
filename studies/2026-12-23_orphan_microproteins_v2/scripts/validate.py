from model import *
import model
import scipy.linalg as la
def direct_test():
    pi=np.arange(1,62,dtype=float);pi/=sum(pi)
    q=matrix(2.3,.17,pi);root=np.sqrt(pi)
    assert np.max(abs(pi@q))<1e-12
    vals,u=np.linalg.eigh(root[:,None]*q/root[None,:])
    A=(root[:,None]*u*np.exp(.34*vals))@(u/root[:,None]).T
    assert np.allclose(A,la.expm(.34*q).T)
    assert np.allclose(A.sum(axis=0),1)
    assert np.allclose(pi@A.T,pi)
    print('direct matrix exponential and stationary probabilities verified')
def robust(fun,x0,**kw):
    return minimize(fun,x0,bounds=kw['bounds'],method='Nelder-Mead',options=dict(xatol=1e-5,fatol=1e-7))
direct_test()
model.minimize=robust
aln=json.load(open('results/alignments.json'))
out={}
for i in ('O21','O39','O32','O41','O42','O46'):
    d=fit(project(aln[i]))
    prev=json.load(open('results/fits/'+i+'.json'))['intact']
    print(i,d['omega'],prev['omega'],d['logL']-prev['logL'],flush=True)
    out[i]=d
dump('results/optimizer_check.json',out)
