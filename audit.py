"""Second implementation for the worked examples. Does not import verify.py.
Run python -I verify.py --out check, then python -I audit.py check.
"""
from pathlib import Path
import csv,json,sys,math
from decimal import Decimal as D
from functools import lru_cache
from itertools import product
from math import fsum, lgamma, exp, log, log1p, sqrt
ROOT=Path(__file__).resolve().parent

def audit_dates(folder):
    with (folder/"dates.csv").open(encoding="utf8",newline="") as fp:
        output=list(csv.DictReader(fp))
    trace={r['date']:r for r in output}
    matched=0
    active=[]
    for a in json.loads((ROOT/'filings.json').read_text(encoding='utf8')):
        week={t:D(w) for t,w,p in a['weekly']}
        total_s,total_r=map(D,a['monthly'])
        for dt,sub,red in a['days']:
            row=trace.pop(dt)
            assert a['url'].split('/')[-3]==row['accession']
            s,r=D(sub),D(red)
            total_s-=s
            total_r-=r
            assert [100*z for z in [s,r,r-s,D(a['a'])]]==[D(row[k]) for k in (
                          'subscriptions_cents','redemptions_cents','outflow_cents','month_end_cents')]
            if dt not in week:
                assert s==r==0 and not row['scale_cents']
                continue
            matched+=1
            prior_dates=[d for d in week if d<dt]
            upper=max(week[max(prior_dates)] if prior_dates else 0,week[dt])
            assert 100*upper==D(row['scale_cents'])
            exact=(r*D('.975')-s)/(D('1.05')*upper)
            assert abs(D(row['stress_lower'])-exact)<=D('5.1e-11')
            if r:
                tolerance=D(row['critical_missing_rate'])
                assert abs((1-tolerance)*r-s-D('.0525')*upper)<D('5.1e-11')*r
            if 39*r>40*s+upper*D("2.1"):
                active.append((dt,round(r/(r-s),4),round(39*r/(39*r-40*s),4)))
        assert total_r==total_s==0
    assert matched==86 and len(output)==87 and not trace
    assert sorted(active)==[(t,D(i),D(j)) for t,i,j in [
         ('2025-05-07','1.0045','1.0046'),('2025-05-30','1.1072','1.1102'),
         ('2026-07-30','1.6722','1.7015')]]
    print("Dates, cents, 86 matches, sensitivity tests and cost limits verified.")

# 4-node Gauss-Legendre quadrature split at the jump. No logarithmic primitive.
NODES=[(-.8611363115940526,.3478548451374538),(-.3399810435848563,.6521451548625461),
       (.3399810435848563,.6521451548625461),(.8611363115940526,.3478548451374538)]
def direct(n,width,slope):
    def val(j):return .5+slope*.1*(sqrt(2)/4-(j-.5)/n)
    @lru_cache(None)
    def actions(k):
        # expected returns to a zero-value seller and to a stayer at the realized count
        d=.05+.1*(k/n-sqrt(2)/4)
        if width==0:
            return (-2*d/(d+.03),0.,1.) if d>.05 else (0.,-2*d/(1-d),0.)
        # Split the standardized uniform variable at the trigger.
        alf=width*.1/n
        p=min(1.,max(0.,.5+(k-n*sqrt(2)/4)/width))
        sell=stay=0.
        for node,weight in NODES:
            y=d+alf*(.5-p*(1-node)/2)
            sell-=p*weight*y/(y+.03)
            y=d+alf*((1-p)*(1+node)/2-.5)
            stay-=(1-p)*weight*y/(1-y)
        return sell,stay,p
    return val,actions

def all_profiles():
    trials=0
    ne=0
    for n,width in product(range(6,14),[0.,1.,1.5]):
        val,at=direct(n,width,25)
        values=[val(j+1) for j in range(n)]
        possible=[]
        for acts in product([False,True],repeat=n):
            trials+=1
            k=sum(acts)
            if all((v+at(k)[0]>=at(k-1)[1] if b else at(k)[1]>=v+at(k+1)[0])
                   for v,b in zip(values,acts)):
                possible.append((k,.1/n*fsum(v for v,b in zip(values,acts) if b)))
        assert len({k for k,_ in possible})==1
        ne+=len(possible)
        k=possible[0][0]
        forced=sum(v+at(k+1)[0]>at(k)[1] for v in values)
        allowed=sum(v+at(k)[0]>=at(k-1)[1] for v in values)
        assert len(possible)==math.comb(allowed-forced,k-forced)
        realized=max(g for j,g in possible)-min(g for j,g in possible)
        assert abs(realized-25*(k-forced)*(allowed-k)*(.1/n)**2)<2e-14
    print(trials,"pure profiles enumerated in 24 games;",ne,"equilibria, exact counts and loss checks passed.")

def long_run(folder):
    with (folder/'pure.csv').open(encoding='utf8') as fp:
        lines=list(csv.DictReader(fp))
    assert len(lines)==2048
    for expected,row in enumerate(lines,10000):
        n,k=int(row['N']),int(row['count'])
        assert n==expected
        val,at=direct(n,1,25)
        # Independently verify the two marginal deviation inequalities and the extreme ranks.
        assert val(k)+at(k)[0]>=at(k-1)[1]
        assert val(k+1)+at(k+1)[0]<=at(k)[1]
        assert abs(float(row['fee_probability'])-at(k)[2])<2e-12
        m,e=int(row["forced"]),int(row["eligible"])
        assert 0<m<=k<=e<n
        assert val(m)+at(k+1)[0]>at(k)[1]>=val(m+1)+at(k+1)[0]
        assert val(e)+at(k)[0]>=at(k-1)[1]>val(e+1)+at(k)[0]
        def block(i,j):
            return (val(i)+val(j))*(j-i+1)/2 if i<=j else 0
        gap=(block(1,k)-block(1,m)-block(e-k+m+1,e))*.1/n
        assert abs(float(row['gap_bp'])-gap)<1e-13
    print("2,048 finite allocations checked by quadrature, marginal values and block sums.")

def sym(folder):
    with (folder/'symmetric.csv').open(encoding='utf8') as fp:
        lines=list(csv.DictReader(fp))
    for row,slope in product(lines,[5,25]):
        n=int(row['N'])
        val,at=direct(n,0,slope)
        root=float(row["q"+str(slope)])
        def prob(m,p,j):
            return exp(lgamma(m+1)-lgamma(j+1)-lgamma(m-j+1)
                       +j*log(p)+(m-j)*log1p(-p))
        def residual(p):
            return .5+slope*.1*(sqrt(2)/4-p)+fsum(
                prob(n-1,p,k)*(at(k+1)[0]-at(k)[1]) for k in range(n))
        l,r=root-5.01e-7,root+5.01e-7
        assert residual(l)>=0>=residual(r)
        for _ in range(14):
            mid=(l+r)/2
            if residual(mid)>0:l=mid
            else:r=mid
        mid=(l+r)/2
        observed=fsum(prob(n,mid,k) for k in range(n+1) if at(k)[2])
        assert abs(observed-float(row['p'+str(slope)]))<5.1e-7
        assert abs((mid-sqrt(2)/4)*sqrt(n)-float(row['shift'+str(slope)]))<5.1e-7
    print("Ten private-value roots, fee probabilities and normalizations checked by log masses.")

def two_size_audit(folder):
    with (folder/"twosizes.csv").open(encoding="utf8") as fp:
        pairs=list(csv.DictReader(fp))
    assert len(pairs)==8
    population=0
    flows=[]
    totals=[]
    for row in pairs:
        L,S,ls,ss=[int(row[k]) for k in ("large","small","sell_large","sell_small")]
        population+=L+S
        lam=sqrt(2)/10
        assert S==int(L/lam)
        u=.1/(L+lam*S)
        delta=(ss-S*sqrt(2)/4)*lam+(ls-L*sqrt(2)/4)
        def integrate(z):
            left=min(1.,max(0.,.5-z))
            sell=hold=cost=0
            for node,w in NODES:
                d=.05+u*(z-.5+left*(1+node)/2)
                hold+=left*w*d/(1-d)
                d=.05+u*(z+.5-(1-left)*(1-node)/2)
                sell+=(1-left)*w*d/(d+.03)
                cost+=(1-left)*w*d
            return sell,hold,1-left,cost
        fee,loss,p,paid=integrate(delta)
        assert abs(p-float(row['incidence']))<3e-11
        margins=[]
        for size,n,k in [(lam,S,ss),(1.,L,ls)]:
            c_down=fee-integrate(delta-size)[1]
            c_up=integrate(delta+size)[0]-loss
            for j in range(n):
                z=.5+2.5*(sqrt(2)/4-(j+.5)/n)
                margins.append(z-c_down if j<k else c_up-z)
        assert min(margins)>0 and abs(min(margins)-float(row['min_gain_to_stay_put_bp']))<8e-11
        if L==10000:
            flows.append(1e11*(.05+u*delta))
            totals.append(paid*1e7)
            assert round(1e11*u,-3)==500000
    print("Eight strict equilibria,",population,"individual incentive checks.")
    print("Mean flows and expected aggregate fees in the 80,710-investor case:",
       [round(x) for x in flows],[round(x) for x in totals])
    assert round(abs(flows[1]-flows[0]),-3)==173000 and round(abs(totals[1]-totals[0]),-3)==346000

if __name__=="__main__":
    if not __debug__:raise RuntimeError("Keep Python assertions enabled.")
    folder=Path(sys.argv[1])
    audit_dates(folder)
    all_profiles()
    long_run(folder)
    sym(folder)
    two_size_audit(folder)
