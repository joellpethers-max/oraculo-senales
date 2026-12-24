"""Motor de la versión EN PRUEBA "al pie de la letra". No lo usa la señal oficial (esa sigue en motor.py).
  inicio            no entrar con velas cerradas antes de esa hora (U27: ruido 9:30-9:45)
  veta              lista de ("HH:MM","HH:MM"): no se entra si la vela del gatillo cierra ahi (dato macro)
  plano             hora maxima (dia de Fed: 13:55)
  cruce39           la entrada exige EMA3 y EMA9 (5 min) del lado del plan
  gatillo           "puerta" | "doji" (T de U3.2 a favor, stop en la mecha) | "ambos"
  vela3             None | "mitad" | "todo": al cierre de la 3.a vela tras la entrada, si hay ganancia (U3.3), y stop a la entrada (U4.4 fase 2)
                    | "siempre": se cierra todo en la 3.a vela, gane o pierda (7-jul-2026: «regla mecánica e inquebrantable»)
  doji_contra       vela lápida (largo) o libélula (corto) tras la entrada: se cierra ya, aunque sea con pérdida mínima (19-jun y 7-jul-2026)
  vela_salida       si hay ganancia y la vela no supera el extremo de la anterior, se cierra
  min_gatillo       5 o 15
"""
import datetime as dt
F="%Y-%m-%d %H:%M:%S"
def doji(o,h,l,c):
    r=h-l
    if r<=0 or abs(c-o)>.1*r: return 0
    a,b=max(o,c),min(o,c)
    if b-l>=.6*r and h-a<=.15*r: return 1
    if h-a>=.6*r and b-l<=.15*r: return -1
    return 0
def _m(v): return int(v["datetime"][11:13])*60+int(v["datetime"][14:16])
def _h(m): return "%02d:%02d"%(m//60,m%60)
def _hm(s): return int(s[:2])*60+int(s[3:5])
def agr(v1,n):
    out=[]
    for v in v1:
        m=_m(v)//n*n
        if out and out[-1]["m"]==m:
            o=out[-1]; o["high"]=max(o["high"],v["high"]); o["low"]=min(o["low"],v["low"]); o["close"]=v["close"]
        else: out.append(dict(m=m,open=v["open"],high=v["high"],low=v["low"],close=v["close"]))
    return out
def simular(p,v1,semilla=(),plano="15:55",limite="11:30",ahora_min=None,x=None):
    """v1: velas de 1 min CERRADAS de la sesion regular. Devuelve eventos. ahora_min: minuto actual (en vivo)."""
    x=x if x is not None else p["ejecucion"]; s=1 if p["direccion"]=="largo" else -1
    n=x.get("min_gatillo",5); ini=_hm(x.get("inicio","09:35")); lim=_hm(limite); fin=min(_hm(plano),_hm(x.get("plano",plano)))
    g=x.get("gatillo","puerta"); tope=ahora_min if ahora_min is not None else 24*60
    v5=[b for b in agr(v1,5) if b["m"]+5<=tope]; vg=[b for b in (v5 if n==5 else agr(v1,n)) if b["m"]+n<=tope]
    e={3:None,9:None}; E={}
    def paso(c):
        for k in e: e[k]=c if e[k] is None else c*2/(k+1)+e[k]*(1-2/(k+1))
    for c in semilla: paso(c)
    for b in v5: paso(b["close"]); E[b["m"]+5]=(e[3],e[9])
    ev=[]; stop=p["stop"]; d=abs(p["puerta"]-stop); ent=None
    for b in vg:
        t=b["m"]+n
        if t<ini or b["m"]>=lim or t>=fin: continue
        if any(_hm(a)<=t<=_hm(z) for a,z in x.get("veta",[])): continue
        c=b["close"]; ok=False; st=stop
        if g in("doji","ambos") and doji(b["open"],b["high"],b["low"],c)==s and s*(p["objetivo1"]-c)>0:
            q=b["low"] if s>0 else b["high"]
            if abs(c-q)>=x.get("min_stop",0): ok,st,tipo=True,q,"doji"
        if not ok and g in("puerta","ambos") and s*(c-p["puerta"])>0:
            if s*(c-p["objetivo1"])>=0 or abs(c-p["puerta"])>x.get("no_perseguir_R",1)*d:
                if not ev: ev.append(dict(tipo="no_persigue",hora=_h(t),precio=c))
                continue
            ok,tipo=True,"puerta"
        if ok and x.get("cruce39"):
            a=E.get(t); ok=bool(a) and s*(a[0]-a[1])>0
        if ok: ent=(t,c,st); ev.append(dict(tipo="entrada",hora=_h(t),precio=c,stop=st,gatillo=tipo)); break
    if not ent:
        if (ahora_min is None and v1) or tope>=lim: ev.append(dict(tipo="sin_gatillo",hora=limite))
        return ev
    t0,pe,stop=ent; mitad=False; o1,o2=p["objetivo1"],p["objetivo2"]
    velas=[]; blo=None; prev=None
    def f(tipo,h,pr): ev.append(dict(tipo=tipo,hora=_h(h),precio=pr)); return ev
    for i,v in enumerate(v1):
        m=_m(v)
        if m<t0: continue
        if m+1>tope: break
        if m>=fin: return f("plano",m,v["open"])
        k=m//5*5
        blo=dict(m=k,open=v["open"],high=v["high"],low=v["low"]) if blo is None or blo["m"]!=k else dict(m=k,open=blo["open"],high=max(blo["high"],v["high"]),low=min(blo["low"],v["low"]))
        c=v["close"]; sig=_m(v1[i+1]) if i+1<len(v1) else None
        cierra=m+1>=k+5 or (sig is not None and sig>=k+5)
        if cierra and s*(c-stop)<=0: return f("breakeven" if mitad else "stop",k+5,c)
        ext=v["high"] if s>0 else v["low"]
        if not mitad and s*(ext-o1)>=0: mitad=True; stop=pe; f("objetivo1",m,o1)
        if mitad and s*(ext-o2)>=0: return f("objetivo2",m,o2)
        if not cierra: continue
        gana=s*(c-pe)>0; velas.append(blo)
        if x.get("vela3")=="siempre" and len(velas)*5==3*n: return f("vela3",k+5,c)
        if x.get("doji_contra") and doji(blo["open"],blo["high"],blo["low"],c)==-s: return f("doji",k+5,c)
        if x.get("vela3") and len(velas)*5==3*n and gana:
            if x["vela3"]=="todo": return f("vela3",k+5,c)
            if not mitad: mitad=True; stop=pe; f("vela3_mitad",k+5,c); continue
        if x.get("vela_salida") and gana and len(velas)>1:
            q=velas[-2]
            if (blo["high"]<q["high"] if s>0 else blo["low"]>q["low"]): return f("vela_salida",k+5,c)
        a=E.get(k+5)
        if mitad and a and gana and s*(c-a[1])<0: return f("trailing",k+5,c)
    return ev
def en_r(p,ev,ultimo=None,costo=0.0):
    """Resultado en R (costo: fraccion del precio por ida y vuelta). None si no hubo entrada."""
    i=next((k for k,e in enumerate(ev) if e["tipo"]=="entrada"),None)
    if i is None: return None
    s=1 if p["direccion"]=="largo" else -1; pe=ev[i]["precio"]; r=abs(pe-ev[i]["stop"]); q,res=1.0,0.0
    for e in ev[i+1:]:
        z=.5 if e["tipo"] in("objetivo1","vela3_mitad") else q
        res+=z*s*(e["precio"]-pe); q-=z
    if q>0 and ultimo is not None: res+=q*s*(ultimo-pe)
    return (res-costo*pe)/r if r else 0.0
