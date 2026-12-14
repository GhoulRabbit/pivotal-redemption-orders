"""Reproduce the tables in Pivotal orders and the incidence of liquidity fees.
Run python -I verify.py. Use --out DIRECTORY to export the audit trail.
No packages, network, or implicit downloads. All data rows are retained.
"""
import argparse
import csv
import hashlib
import json
import math
import statistics
from datetime import date
from decimal import Decimal as D, getcontext
from fractions import Fraction as Q
from pathlib import Path
from functools import lru_cache

BASE = Path(__file__).resolve().parent
getcontext().prec = 42
ZERO, ONE = D(0), D(1)
DATAHASH = "65b2c74b934b08e7b54a095c8977c5c5b86605e6ecc7c56f7d61f22de4867bfc"
def fixed(q, places=3):
    if isinstance(q, Q):
        q = D(q.numerator) / q.denominator
    return f"{q:.{places}f}"

def cents(s):
    assert isinstance(s, str) and s.count(".")==1 and len(s.split(".")[1])==2
    n=Q(s)*100
    assert n.denominator==1 and n>=0
    return n.numerator

def dump(folder, file, headings, rows):
    if folder is not None:
        with (folder/file).open("w",encoding="utf8",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(headings)
            w.writerows(rows)

def sources(folder):
    f=BASE/"filings.json"
    assert hashlib.sha256(f.read_bytes().replace(b"\r\n",b"\n")).hexdigest()==DATAHASH
    filings=json.loads(f.read_text(encoding="utf8"))
    assert len(filings)==len({r["url"] for r in filings})==4
    overview, joined, singles, trace, stress=[], [], [], [], []
    for fund in sorted(filings,key=lambda f:(f["series"],f["report"])):
        assert fund['affiliated'] and not (fund['fees'] or fund['retail'])
        acc=fund["url"].split("/")[-3]
        assert len(acc)==18 and acc.isdigit() and '1022695/' in fund['url']
        a,liab=cents(fund["a"]),cents(fund["liabilities"])
        days=[(t,cents(s),cents(r)) for t,s,r in fund["days"]]
        weekly={t:(cents(w),Q(p)) for t,w,p in fund["weekly"]}
        assert len(weekly)==len(fund['weekly'])
        assert all(99<=p<=100 for w,p in weekly.values())
        dates=[t for t,_,_ in days]
        assert sorted(set(dates))==dates and set(weekly)<=set(dates)
        assert all(t[:7]==fund['report'][:7] and date.fromisoformat(t).weekday()<5 for t in dates)
        sm,rm=map(cents,fund["monthly"])
        assert [sm,rm]==[sum(x[j] for x in days) for j in [1,2]]
        label="Cash" if fund["series"]=="S000007179" else "Tax-free"
        nout=sum(r>s for t,s,r in days)
        overview.append([label, fund['report'][:7],len(days),len(weekly),nout,
                         fixed(Q(a,10**11)),fixed(Q(sm,10**11)),fixed(Q(rm,10**11))])
        wend=weekly[dates[-1]][0]
        assert abs(Q(wend,a+liab)-1)<Q(1,1000)
        prev=None
        for t,s,r in days:
            if t not in weekly:
                assert r==s==0 and t=="2026-07-03"
                trace.append([acc,t,a,s,r,0,"","","","","","","",""])
                continue
            w,pct=weekly[t]
            m=max(w,prev or w)
            dn=r-s
            ds=Q(39,40)*r-s
            stressed=ds/Q(105*m,100)
            critical=1-Q(2000*s+105*m,2000*r) if r else None
            joined.append((label,t,a,s,r,m,stressed))
            if prev is None:
                singles.append(t)
            if stressed>Q(1,20):
                assert critical>Q(1,40) and prev is not None
                fee=Q(r,dn)
                cost=Q(39*r,40)/ds
                assert cost>=fee and cost*(1-Q(40*s,39*r))==1
                stress.append([t,fixed(Q(100*r,a),2),fixed(Q(100*s,a),2),
                               fixed(Q(100*dn,a),2),fixed(Q(m,10**11),2),
                               fixed(100*stressed,2),fixed(100*critical,2),fixed(fee,4),fixed(cost,4)])
            trace.append([acc,t,a,s,r,dn,w,str(pct),prev or "",m,
                          fixed(Q(dn,a),10),fixed(Q(dn,m),10),
                          fixed(stressed,10),"" if critical is None else fixed(critical,10)])
            prev=w
    assert (len(trace),len(joined),len(singles))==(87,86,4)
    assert sum(r>s for _,_,_,s,r,_,_ in joined)==46
    chosen={r[0] for r in stress}
    assert chosen=={'2025-05-07','2025-05-30','2026-07-30'}
    for scale in ["eom","wla"]:
        assert {t for _,t,a,s,r,m,y in joined if (r-s)*20>(a if scale=="eom" else m)}==chosen
    rr=next(x for x in joined if x[1]=="2026-04-13")
    assert fixed(Q(100*rr[4],rr[2]),2)=="8.75" and fixed(Q(100*(rr[4]-rr[3]),rr[2]),2)=="4.52"
    print("4 EDGAR filings, 8 exact monthly sums, 87 B.7 rows, 86 A.13 matches, 46 net outflows.")
    print("3 stress rows. Last 2 columns: exact-flow and stressed cost boundaries (bp per net dollar).")
    for r in sorted(stress): print(" ".join(r))
    dump(folder,"dates.csv",["accession","date","month_end_cents","subscriptions_cents","redemptions_cents",
          "outflow_cents","weekly_cents","weekly_pct","previous_weekly_cents","scale_cents",
          "outflow_per_eom","outflow_per_scale","stress_lower","critical_missing_rate"],trace)
    return overview,sorted(stress)

# Numerical illustration in basis points per dollar. The shock has
# total support width 'width' measured in equal strategic tickets.
a=D("0.1")
s=D("0.03")
theta=D("0.05")
v=D("0.5")
q=D(2).sqrt()/4
x=a*q
d0=theta-x
f=2*theta/(theta+s)
h=2*theta/(1-theta)
b=v+h
pi=b/(f+h)
top=b/f
def clamp(t):
    return min(ONE,max(ZERO,t))

def value(t,gamma=25):
    return v+gamma*(x-t)

def exp_cost(lo,hi):
    """Unconditional mean fee per redeemer, stay cost per remaining dollar and event probability."""
    assert ZERO<lo<=hi<1 and theta>s
    if lo==hi:
        return (2*lo/(lo+s),ZERO,ONE) if lo>theta else (ZERO,2*lo/(1-lo),ZERO)
    z=max(lo,min(hi,theta))
    width=hi-lo
    fee=2*((hi-z)-s*((hi+s)/(z+s)).ln())/width
    stay=2*((1-z)/(1-lo)).ln()/(-width)-2*(z-lo)/width
    return fee,stay,(hi-z)/width

def cost_function(n,width):
    u=a/n
    @lru_cache(None)
    def charge(k):
        d=d0+k*u
        return exp_cost(d-u*width/2,d+u*width/2)
    @lru_cache(None)
    def cutoff(j):
        return charge(j)[0]-charge(j-1)[1]
    return charge,cutoff

def rev(t,gamma=25):
    return max(ZERO,min(a,x+(v-t)/gamma))

def pure(n,width=ONE,gamma=25):
    u=a/n
    charge,cut=cost_function(n,width)
    def val(j):return value((D(j)-D(".5"))*u,gamma)
    def last(ok):
        left,right=0,n+1
        while left+1<right:
            mid=(left+right)//2
            if ok(mid):left=mid
            else:right=mid
        return left
    k=last(lambda j:val(j)>=cut(j))
    assert 0<k<n and val(k)>=cut(k) and val(k+1)<cut(k+1)
    low,high=cut(k),cut(k+1)
    forced=last(lambda j:val(j)>high)
    eligible=last(lambda j:val(j)>=low)
    assert forced<=k<=eligible
    gap=gamma*(k-forced)*(eligible-k)*u*u
    return k,charge(k)[2],low,high,forced,eligible,gap

def binomial(n,t):
    """All masses, accumulated outwards from the mode without large powers."""
    if t<=0:return [1.0]+[0.0]*n
    if t>=1:return [0.0]*n+[1.0]
    mode=int((n+1)*t)
    z=t/(1-t)
    w=[0.0]*(n+1)
    w[mode]=1.0
    for j in range(mode+1,n+1):w[j]=w[j-1]*z*(n-j+1)/j
    for j in range(mode-1,-1,-1):w[j]=w[j+1]*(j+1)/(z*(n-j))
    scale=math.fsum(w)
    return [r/scale for r in w]

def symmetric(n,gamma):
    # Zero noise. Conditional on an order, the count is one plus Bin(n-1,t).
    charge,cut=cost_function(n,ZERO)
    cost=[float(cut(j)) for j in range(1,n+1)]
    assert all(r-l > -gamma*float(a)/n for l,r in zip(cost,cost[1:]))
    def residual(t):
        return float(v)+gamma*float(a)*(float(q)-t)-math.fsum(z*w for z,w in zip(cost,binomial(n-1,t)))
    l,r=0.,1.
    assert residual(l)>0 and residual(r)<0
    for _ in range(53):
        t=(l+r)/2
        if residual(t)>0:l=t
        else:r=t
    t=(l+r)/2
    assert abs(residual(t))<5e-13
    p=math.fsum(w*float(charge(j)[2]) for j,w in enumerate(binomial(n,t)))
    return t,p,(t-float(q))*math.sqrt(n)

def theoretical_limits():
    assert f==Q(5,4) and abs(19*h-2)<D("1e-39")
    assert abs(103*pi-46)<D("1e-38") and abs(95*top-46)<D("1e-38")
    results=[]
    for width in [1,2,4,10,50]:
        lower=max(ZERO,(b-f/width)/(f+h))
        upper=min(top,(b+h/width)/(f+h))
        assert abs(f*upper+h*lower-b)<D("1e-38")
        er=upper-lower
        results.append([width,fixed(lower,5),fixed(upper,5),fixed(er,5)])
    print("q, diffuse p, upper p, atom at zero, mean across one-ticket phases:",
          *(fixed(z,7) for z in [q,pi,top,1-top,top*top/2]))
    for p in [ZERO,D(".25"),top]:
        m=rev(f+h*p-h)
        e=rev(f*p-h)
        gap=25*(x-m)*(e-x)
        print("p, required mass, eligible mass, worst sorting loss bp, USD on 100bn:",
              *(fixed(y,7) for y in [p,m,e,gap]),fixed(gap*10**7,0))
    private_u=(value(a,5)+h)/f
    print("Private gamma 5: min/max, upper p for rigid allocations, loss bp, USD on 100bn:",
          *(fixed(z,7) for z in [value(a,5),value(0,5),private_u,5*x*(a-x)/2]),
          fixed(5*x*(a-x)*10**7/2,0))
    return results


def experiments(folder):
    finite,sim=[],[]
    for n in [100,101,102,10000,10001,10002,10003,10004,10005,10006,10007,10008]:
        k,p,low,high,r,e,gap=pure(n)
        finite.append([n,k,fixed(100*(d0+k*a/n),6),fixed(p,5),r,e,fixed(10**7*gap,0)])
    for n in [25,100,400,1600,6400]:
        row=[n]
        for gamma in [5,25]:
            t,p,shift=symmetric(n,gamma)
            row.extend([fixed(t,6),fixed(p,6),fixed(shift,6)])
        sim.append(row)
    print("Finite pure: N, k, central net %, p, required, eligible, max loss in USD.")
    for row in finite:print(*row)
    print("Symmetric: N and (action rate, fee probability, scaled deviation) by slope 5,25.")
    for row in sim:print(*row)
    target=math.sqrt(float(q*(1-q)))*statistics.NormalDist().inv_cdf(float(pi))
    print("Asymptotic scaled deviation:",fixed(target,7))
    assert abs(float(sim[-1][5])-float(pi))<.01
    dump(folder,"symmetric.csv",["N","q5","p5","shift5","q25","p25","shift25"],sim)
    # Direct finite checks of the phase formula, without drawing pseudo-random phases.
    phase=[]
    for n in range(10000,12048):
        k,p,low,high,r,e,gap=pure(n)
        ideal=clamp(top-((n*q+top-D(".5"))%1))
        phase.append((n,k,p,ideal,r,e,gap))
    pbar=sum(row[2] for row in phase)/len(phase)
    mass0=Q(sum(row[2]==0 for row in phase),len(phase))
    print("N=10000..12047: mean p and zero fraction",fixed(pbar,7),fixed(mass0,7))
    assert abs(pbar-top**2/2)<D(".003") and abs(D(mass0.numerator)/mass0.denominator-(1-top))<D(".004")
    dump(folder,"pure.csv",["N","count","fee_probability","asymptotic_phase","forced","eligible","gap_bp"],phase)
    return finite,sim

def tex(name,rows):
    return "\\newcommand{\\"+name+"}{%\n"+"".join(" & ".join(map(str,row))+r" \\"+"\n" for row in rows)+"}\n"


def two_sizes(n,price):
    """Public values, two order sizes. The returned profile sells top ranks in each class."""
    lam=D(2).sqrt()/10
    small=int(n/lam)
    u=a/(n+lam*small)
    orders=[small,n]
    ratios=[lam,ONE]
    # At incidence .1 the small-order constraint binds. Use a vanishing
    # safety margin to keep all holders' deviations strictly negative.
    small_m=rev(f*min(ONE,price+lam)+h*price-h)
    ideal=max(small_m,x)
    j0=int(ideal*small/a)
    kappa=x/u
    t=price-D(".5")
    best=None
    # Search a shrinking rank neighborhood of width O(1/sqrt(n)).
    for j in range(j0-1,j0+int(10*math.sqrt(n))+2):
        k=round(kappa+t-lam*j)
        if not(0<j<small and 0<k<n):continue
        z=lam*j+k-kappa
        if abs(z-t)>D(".3"):continue
        center=theta+u*z
        def cost(shift):
            c=center+u*shift
            return exp_cost(c-u/2,c+u/2)
        fee,stay,p=cost(0)
        margin=D(100)
        for r,N,l in zip([j,k],orders,ratios):
            seller=value(a*(D(r)-D(".5"))/N)-fee+cost(-l)[1]
            waiter=cost(l)[0]-stay-value(a*(D(r)+D(".5"))/N)
            margin=min(margin,seller,waiter)
        if margin<=0:continue
        err=abs(p-price)
        score=err+abs(a*j/small-ideal)
        if best is None or score<best[0]:
            best=(score,n,small,j,k,p,margin,z,u)
    assert best is not None
    return best[1:]

def hetero(folder):
    lam=D(2).sqrt()/10
    central=(b+h*lam/2)/(f+h/2)
    sort_l,sort_r=(b-f*lam)/(f+h),(b+h*lam)/(f+h)
    delt=(b-f*(D(".1")+lam)-h/10)/25
    gap=25*delt**2/2
    print("Two sizes, upper probability, sorting interval, excess rank, minimum loss on 100bn:",
           *(fixed(t,8) for t in [central,sort_l,sort_r,delt]),fixed(gap*10**7,0))
    cert,rows=[],[]
    for n in [100,1000,10000,100000]:
        for pstar in [D(".1"),pi]:
            n,small,j,k,p,margin,z,u=two_sizes(n,pstar)
            assert abs(p-pstar)<D(".05")
            rows.append([n,small,k,j,fixed(pstar,5),fixed(p,6),fixed(margin,6)])
            cert.append([n,small,j,k,pstar,p,margin,z,u])
            print(*rows[-1])
    dump(folder,"twosizes.csv",["large","small","sell_small","sell_large","target","incidence",
            "min_gain_to_stay_put_bp","excess_orders","largest_unit"],cert)
    return rows

def main():
    if not __debug__:
        raise RuntimeError("Keep Python assertions enabled.")
    arg=argparse.ArgumentParser()
    arg.add_argument("--out",type=Path,help="write the tables and CSV trace into this directory")
    cfg=arg.parse_args()
    folder=cfg.out
    if folder:folder.mkdir(parents=True,exist_ok=True)
    summary,stress=sources(folder)
    intervals=theoretical_limits()
    finite,sim=experiments(folder)
    sizes=hetero(folder)
    tables=(tex('SourceRows',summary)+tex('StressRows',stress)+tex('WidthRows',intervals)
            +tex('PureRows',finite[:9])+tex('PrivateRows',sim)+tex('SizeRows',sizes))
    if folder:
        (folder/"tables.tex").write_text(tables,encoding="utf8",newline="\n")
    else:
        assert tables==(BASE/"tables.tex").read_text(encoding="utf8")
    print("All checks passed. Numerical checks cover the examples, not the general theorems.")

if __name__=="__main__":
    main()
