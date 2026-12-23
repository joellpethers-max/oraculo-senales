"""Version ZONAS: solo se entra en un nivel exacto, con vela de confirmacion de 15 min. Reglas literales de blog y videos.
Una sola funcion para la prueba historica y para el proceso en vivo."""
TOL=.0015   # [fijado] "a pocos centimos del nivel" = 0,15 % (el umbral de la Alerta 95 % del manual)
CERCA=.005  # [fijado] la entrada debe seguir a 0,5 % o menos del nivel: mas lejos ya no es la zona
def doji(o,h,l,c):
    r=h-l
    if r<=0 or abs(c-o)>.1*r: return 0
    a,b=max(o,c),min(o,c)
    if b-l>=.6*r and h-a<=.15*r: return 1
    if h-a>=.6*r and b-l<=.15*r: return -1
    return 0
def indic(cierres):
    """EMA 3/9/20/50 y Bollinger de una lista de cierres de 15 min; devuelve listas."""
    E={}
    for n in(3,9,20,50):
        k=2/(n+1); e=cierres[0]; L=[]
        for c in cierres: e=c*k+e*(1-k); L.append(e)
        E[n]=L
    return E
def banda(c,i):
    w=c[max(0,i-19):i+1]; m=sum(w)/len(w); sd=(sum((x-m)**2 for x in w)/len(w))**.5; return m-2*sd,m+2*sd
def entrada(V,s,niveles,ini,fin,x,previas):
    """V: velas de 15 min [m,o,h,l,c] CERRADAS de la sesion; previas: cierres de 15 min anteriores. Devuelve dict o None."""
    C=list(previas)+[v[4] for v in V]; E=indic(C); n0=len(previas)
    for j,v in enumerate(V):
        t=v[0]+15
        if t<ini or t>fin: continue
        if any(a<=t<=b for a,b in x.get('veta',())): continue
        i=n0+j; c=v[4]; e3,e9,e20,e50=(E[n][i] for n in(3,9,20,50)); kv=x.get('k',1.); tol=TOL*kv*c; mst=TOL*max(kv,.4)*c   # k: cuanto se mueve el activo frente a NVDA (1 = NVDA)
        rec=V[max(0,j-2):j+1]
        zona=None
        if x.get('zona',1):   # el precio toco un nivel (soporte en largos, resistencia en cortos) en las ultimas 3 velas y lo respeto
            for q in niveles+([e50] if x.get('ema50',1) else []):
                if 0<s*(c-q)<=x.get('cerca',CERCA)*kv*c and any(abs((w[3] if s>0 else w[2])-q)<=tol for w in rec): zona=q if zona is None or abs(c-q)<abs(c-zona) else zona
            if zona is None: continue
        g=None
        if x.get('cruce',1) and s*(e3-e9)>0 and s*(c-e9)>0 and any(s*(E[3][k]-E[9][k])<=0 for k in range(max(0,i-3),i)): g='cruce 3/9'
        if x.get('doji',1) and doji(*v[1:])==s: g='libelula' if s>0 else 'lapida'
        if not g: continue
        if x.get('zombie',1) and (min(e20,e50)<c<max(e20,e50) or abs(c-e20)<=tol): continue
        lo,hi=banda(C,i)
        if x.get('bandas',1) and (c>=hi if s>0 else c<=lo): continue
        ext=min(w[3] for w in rec) if s>0 else max(w[2] for w in rec)
        st=ext if s*(c-ext)>=mst else c-s*mst      # fase 1: extremo de la mecha; minimo 0,15 % para que el spread no pese
        d=abs(c-st)
        if d>x.get('max_riesgo',.02)*c: continue
        nv=sorted((q for q in niveles if s*(q-c)>0),key=lambda q:s*q)
        o1=next((q for q in nv if s*(q-c)>=d),None)
        if o1 is None: o1=c+s*1.5*d
        elif x.get('espacio',1) and any(tol<s*(q-c)<.5*d for q in nv): continue   # techo pegado: no hay recorrido
        o2=next((q for q in nv if s*(q-o1)>=.5*d),o1+s*d)
        return dict(t=t,pe=c,stop=st,o1=o1,o2=o2,zona=zona,gatillo=g,j=j)
    return None
def gestion(V1,V,en,s,plano,x):
    """V1: velas de 1 min [m,o,h,l,c]. Devuelve (salidas [(fraccion,precio,motivo,minuto)], abierta)."""
    pe,st,o1,o2=en['pe'],en['stop'],en['o1'],en['o2']; q=1.; S=[]; k=0; prev=V[en['j']]
    cj=en['j']
    fin={v[0]+15:(i,v) for i,v in enumerate(V)}
    for a,(m,o,h,l,c) in enumerate(V1):
        if m<en['t']: continue
        sig=V1[a+1][0] if a+1<len(V1) else m+1          # si a la fuente le falta el ultimo minuto, el bloque se cierra igual
        f5=(m//5+1)*5; c5=sig>=f5; f15=(m//15+1)*15
        if m>=plano: S.append((q,o,'fin de sesion',m)); return S,0
        if c5 and s*(c-st)<=0: S.append((q,c,'stop' if q==1 else 'stop en la entrada',f5)); return S,0
        f=h if s>0 else l
        if q==1 and s*(f-o1)>=0: S.append((.5,o1,'objetivo 1',m)); q=.5; st=pe
        if q==.5 and s*(f-o2)>=0: S.append((q,o2,'objetivo 2',m)); return S,0
        z=fin.get(f15) if sig>=f15 else None
        if z and z[0]>cj:
            i,v=z; k+=1; gana=s*(c-pe)>0
            if gana and doji(*v[1:])==-s: S.append((q,c,'doji contrario',f15)); return S,0
            if gana and k>1 and (v[2]<prev[2] if s>0 else v[3]>prev[3]): S.append((q,c,'vela de salida',f15)); return S,0
            if k>=3: S.append((q,c,'3.ª vela',f15)); return S,0
            prev=v
    return S,q
def en_r(en,S,s,costo=0.,q=0,ult=None):
    r=abs(en['pe']-en['stop']); g=sum(a*s*(p-en['pe']) for a,p,*_ in S)+(q*s*(ult-en['pe']) if q else 0)
    return (g-costo*en['pe'])/r
def quince(R):
    """Agrupa velas [minuto,o,h,l,c] en velas de 15 min."""
    out=[]
    for k,o,h,l,c in R:
        b=k//15*15
        if out and out[-1][0]==b: u=out[-1]; u[2]=max(u[2],h); u[3]=min(u[3],l); u[4]=c
        else: out.append([b,o,h,l,c])
    return out
def niveles(i,hi,lo,a4,noche=None):
    """Zonas exactas de NVDA. i: letra_plan.indicadores(); hi/lo: pre-mercado; a4: precio de las 4:00; noche: (max,min) de 21:00 a 4:00."""
    a=i["ant"]; H,L=a["high"],a["low"]; t=(H-L)/3
    N={"máximo de ayer":H,"mínimo de ayer":L,"cierre de ayer":a["close"],"tercio superior de ayer":H-t,"tercio inferior de ayer":L+t,
       "banda superior diaria":i["bu"],"banda inferior diaria":i["bl"],"EMA 20 diaria":i["e20"],"EMA 50 diaria":i["e50"],"EMA 200 diaria":i["e200"],"SAR diario":i["sar"],
       "máximo del pre-mercado":hi,"mínimo del pre-mercado":lo,"precio de las 4:00":a4}
    if noche: N["máximo de la noche"],N["mínimo de la noche"]=noche
    return N
