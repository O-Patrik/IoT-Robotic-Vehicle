import math

def calculate(rows):
    result={}
    for kind,unit in [('linear',100),('angular',90)]:
        samples=[(float(t),float(a)) for k,t,a in rows if k==kind]
        if not samples: continue
        if any(not math.isfinite(t) or not math.isfinite(a) or t<=0 or a<=0 for t,a in samples): raise ValueError('Valorile trebuie să fie finite și pozitive.')
        rates=[a/t for t,a in samples]; rate=sum(rates)/len(rates)
        result[kind]=(unit/rate,rate,len(samples))
    return result
