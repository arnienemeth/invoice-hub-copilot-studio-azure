"""Generates the fictitious demo data in data/ (Linux: needs reportlab, Pillow, poppler-utils and the DejaVu fonts)."""
import random, csv, os, datetime as dt, io
from decimal import Decimal, ROUND_HALF_UP
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
random.seed(2027)
pdfmetrics.registerFont(TTFont('DV','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVB','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
OUT=os.environ.get('SAMPLE_OUT','data_generated')   # does not overwrite data/
for d in ['incoming/pdf','incoming/scan','incoming/xml','master','receivables','bank','expected']:
    os.makedirs(f'{OUT}/{d}',exist_ok=True)
D=lambda x: Decimal(str(x)).quantize(Decimal('0.01'),ROUND_HALF_UP)
def iban(bank,acc):
    bban=f'{bank}{"000000"}{acc:010d}'
    n=int(''.join(str(int(c,36)) for c in bban+'SK00'))
    return f'SK{98-n%97:02d}{bban}'
def fmt_iban(i): return ' '.join(i[k:k+4] for k in range(0,len(i),4))
def money(x): return f'{x:,.2f}'.replace(',',' ').replace('.',',')+' €'
ME=dict(name='TatraTech s.r.o.',street='Priemyselná 12',city='917 01 Trnava',ico='51234567',dic='2120654321',icdph='SK2120654321',iban=iban('1100',2934556781))
CC={'VYR':'Výroba','IT':'IT','OBCH':'Obchod','ADM':'Administratíva'}
ACC={'501':'Spotreba materiálu','502':'Spotreba energie','511':'Opravy a udržiavanie','512':'Cestovné','513':'Náklady na reprezentáciu','518':'Ostatné služby'}
SUP=[ # name, street, city, cc, acc, items, terms
('ElektroMat s.r.o.','Hlavná 45','949 01 Nitra','VYR','501',[('Elektroinštalačný materiál – káble CYKY 3x2,5',m,'m',1.85) for m in [1]],14),
('SlovEnergia a.s.','Mlynské nivy 5','821 09 Bratislava','VYR','502',[('Dodávka elektriny – mesačná záloha',1,'mes.',None)],14),
('CloudNet Slovakia s.r.o.','Karadžičova 8','821 08 Bratislava','IT','518',[('Cloud hosting – virtuálne servery',1,'mes.',None),('Zálohovanie dát 2 TB',1,'mes.',None)],30),
('KancelPlus s.r.o.','Štefánikova 22','917 01 Trnava','ADM','501',[('Kancelársky papier A4, 80 g',None,'bal.',3.90),('Tonery HP 59A',None,'ks',79.00)],14),
('AutoServis Žilina s.r.o.','Kamenná 3','010 01 Žilina','OBCH','511',[('Servisná prehliadka – Škoda Octavia',1,'ks',None),('Výmena zimných pneumatík',1,'ks',None)],14),
('CleanPro s.r.o.','Bratislavská 14','917 01 Trnava','ADM','518',[('Upratovanie kancelárií – mesačný paušál',1,'mes.',None)],14),
('TeleSpoj a.s.','Bajkalská 28','821 01 Bratislava','IT','518',[('Mobilné služby – firemný paušál',1,'mes.',None),('Internet 1 Gb/s',1,'mes.',None)],14),
('Strojservis Hlohovec s.r.o.','Priemyselná 2','920 01 Hlohovec','VYR','511',[('Oprava CNC frézky – práca technika',None,'hod.',38.00),('Náhradné diely – ložiská',None,'ks',24.50)],30),
('Hotel Tatry Business s.r.o.','Kežmarská 10','058 01 Poprad','OBCH','512',[('Ubytovanie – obchodná cesta',None,'noc',89.00)],7),
('Gastro Event s.r.o.','Hlavná 1','917 01 Trnava','OBCH','513',[('Catering – stretnutie so zákazníkom',1,'ks',None)],14),
('Účtovníctvo Plus s.r.o.','Dolné Rybníky 4','917 01 Trnava','ADM','518',[('Vedenie účtovníctva – mesačný paušál',1,'mes.',None)],14),
('Chemika Slovakia s.r.o.','Chemická 9','945 01 Komárno','VYR','501',[('Priemyselné mazivo 20 l',None,'ks',64.00),('Čistiace prostriedky',None,'ks',12.40)],30),
('Logistika Váh s.r.o.','Nábrežná 6','921 01 Piešťany','VYR','518',[('Preprava tovaru – kamión Trnava–Brno',None,'jazda',420.00)],30),
('SecureGuard SBS s.r.o.','Bezpečná 7','917 01 Trnava','ADM','518',[('Strážna služba – objekt Priemyselná',1,'mes.',None)],14),
('SoftLicence s.r.o.','Prievozská 4','821 09 Bratislava','IT','518',[('Licencie Microsoft 365 Business Standard',None,'lic.',11.70)],14),
]
suppliers=[]
for i,s in enumerate(SUP):
    dic=f'20{random.randint(10000000,99999999)}'
    suppliers.append(dict(name=s[0],street=s[1],city=s[2],cc=s[3],acc=s[4],items=s[5],terms=s[6],ico=f'{random.randint(30000000,54999999)}',dic=dic,icdph='SK'+dic,
        iban=iban(random.choice(['0200','0900','1100','7500','5600']),random.randint(1000000000,4999999999)),prefix=f'{random.randint(2,9)}{i:02d}'))
with open(f'{OUT}/master/suppliers.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['supplier','ico','dic','ic_dph','iban','default_cost_center','default_account','payment_terms_days','address'])
    for s in suppliers: w.writerow([s['name'],s['ico'],s['dic'],s['icdph'],s['iban'],s['cc'],s['acc'],s['terms'],f"{s['street']}, {s['city']}"])
with open(f'{OUT}/master/cost_centers.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['code','name','approver','approval_limit_eur'])
    for (k,v),ap,lim in zip(CC.items(),['Peter Kováč (vedúci výroby)','Martin Novák (IT manažér)','Lucia Horváthová (obchodná riaditeľka)','Jana Baláková (finančná manažérka)'],[5000,3000,3000,2000]): w.writerow([k,v,ap,lim])
with open(f'{OUT}/master/accounts.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['account','name'])
    for k,v in ACC.items(): w.writerow([k,v])
# ---------- incoming invoices ----------
def build_lines(s):
    L=[]
    for desc,q,u,p in s['items']:
        q=q if q else random.choice([2,3,4,5,8,10,12,20,50])
        if desc.startswith('Elektro'): q=random.choice([100,150,200,300])
        p=p if p else round(random.uniform(60,900),2)
        if 'elektriny' in desc: p=round(random.uniform(1800,3200),2)
        if 'Strážna' in desc: p=1450.0
        if 'Upratovanie' in desc: p=640.0
        if 'účtovníctva' in desc: p=390.0
        L.append(dict(desc=desc,qty=q,unit=u,price=D(p)))
    return L
invoices=[]; plan=[]
base=dt.date(2026,10,1)
fmt_choice=['pdf']*36+['scan']*4+['xml']*20
random.shuffle(fmt_choice)
for n in range(60):
    s=suppliers[n%15] if n<45 else random.choice(suppliers)
    issue=base+dt.timedelta(days=random.randint(0,80))
    inv=dict(n=n,sup=s,number=f"{issue.year}{s['prefix']}{random.randint(100,999)}",issue=issue,delivery=issue-dt.timedelta(days=random.randint(0,5)),
             due=issue+dt.timedelta(days=s['terms']),lines=build_lines(s),vat=Decimal('23'),fmt=fmt_choice[n],issues=[],iban=s['iban'],icdph=s['icdph'],stated_total=None,line_err=False)
    if s['acc']=='512' : inv['vat']=Decimal('5')
    invoices.append(inv)
def inject(idx,kind):
    v=invoices[idx]
    if kind=='WRONG_TOTAL': v['stated_total_delta']=D(random.choice([100,10,-50]))
    if kind=='WRONG_VAT_RATE': v['vat']=Decimal('20')
    if kind=='IBAN_CHANGED': v['iban']=iban('8360',random.randint(5000000000,9999999999))
    if kind=='INVALID_VAT_ID': v['icdph']='SK'+v['sup']['dic'][:-1]
    if kind=='DUE_BEFORE_ISSUE': v['due']=v['issue']-dt.timedelta(days=10)
    if kind=='LINE_MATH_ERROR': v['line_err']=True
    v['issues'].append(kind)
for idx,k in [(3,'WRONG_TOTAL'),(17,'WRONG_TOTAL'),(8,'WRONG_VAT_RATE'),(29,'WRONG_VAT_RATE'),(12,'IBAN_CHANGED'),(41,'IBAN_CHANGED'),(22,'INVALID_VAT_ID'),(35,'DUE_BEFORE_ISSUE'),(50,'LINE_MATH_ERROR')]:
    inject(idx,k)
# duplicates: copies of 5 and 26 (one as other format)
for src,fm in [(5,'pdf'),(26,'xml')]:
    c=dict(invoices[src]); c['n']=len(invoices); c['fmt']=fm; c['issues']=['DUPLICATE']; c['dup_of']=src; invoices.append(c)
def totals(v):
    base=sum(D(l['qty']*l['price']) for l in v['lines']); vat=D(base*v['vat']/100); tot=base+vat
    stated=tot+v.get('stated_total_delta',Decimal('0')); return base,vat,tot,stated
def draw_pdf(v,path):
    c=canvas.Canvas(path,pagesize=A4); W,H=A4; s=v['sup']
    c.setFillColor(colors.HexColor('#1F3864')); c.rect(0,H-70,W,70,fill=1,stroke=0)
    c.setFillColor(colors.white); c.setFont('DVB',18); c.drawString(40,H-45,'FAKTÚRA – DAŇOVÝ DOKLAD'); c.setFont('DV',11); c.drawRightString(W-40,H-45,f"č. {v['number']}")
    c.setFillColor(colors.black); y=H-110
    c.setFont('DVB',10); c.drawString(40,y,'Dodávateľ'); c.drawString(310,y,'Odberateľ'); c.setFont('DV',9.5)
    L=[s['name'],s['street'],s['city'],f"IČO: {s['ico']}",f"DIČ: {s['dic']}",f"IČ DPH: {v['icdph']}"]
    R=[ME['name'],ME['street'],ME['city'],f"IČO: {ME['ico']}",f"DIČ: {ME['dic']}",f"IČ DPH: {ME['icdph']}"]
    for i,(a,b) in enumerate(zip(L,R)): c.drawString(40,y-16-i*14,a); c.drawString(310,y-16-i*14,b)
    y-=120; c.setFont('DV',9.5)
    meta=[('Dátum vystavenia',v['issue'].strftime('%d.%m.%Y')),('Dátum dodania',v['delivery'].strftime('%d.%m.%Y')),('Dátum splatnosti',v['due'].strftime('%d.%m.%Y')),('Variabilný symbol',v['number']),('Forma úhrady','bankový prevod'),('IBAN',fmt_iban(v['iban']))]
    for i,(a,b) in enumerate(meta): c.drawString(40,y-i*14,a+':'); c.drawString(160,y-i*14,b)
    y-=110; c.setFillColor(colors.HexColor('#E8EEF7')); c.rect(35,y-4,W-70,18,fill=1,stroke=0); c.setFillColor(colors.black); c.setFont('DVB',9)
    for x,t in [(40,'Popis'),(270,'Množstvo'),(325,'MJ'),(375,'Cena/MJ'),(440,'DPH'),(W-45,'Spolu bez DPH')]:
        (c.drawRightString if t=='Spolu bez DPH' else c.drawString)(x,y,t)
    c.setFont('DV',9); y-=20
    for l in v['lines']:
        lt=D(l['qty']*l['price'])+(D(37) if v['line_err'] else 0)
        c.drawString(40,y,l['desc'][:42]); c.drawString(270,y,str(l['qty'])); c.drawString(325,y,l['unit']); c.drawString(375,y,money(l['price'])); c.drawString(440,y,f"{v['vat']} %"); c.drawRightString(W-45,y,money(lt)); y-=16
    base,vat,tot,stated=totals(v)
    y-=20; c.line(330,y+10,W-40,y+10)
    for a,b in [('Základ dane',money(base)),(f"DPH {v['vat']} %",money(vat))]:
        c.drawString(340,y,a); c.drawRightString(W-45,y,b); y-=16
    c.setFont('DVB',12); c.drawString(340,y-6,'Spolu na úhradu'); c.drawRightString(W-45,y-6,money(stated))
    c.setFont('DV',8); c.setFillColor(colors.grey); c.drawString(40,40,f"{s['name']} je zapísaná v Obchodnom registri. Fiktívny doklad vytvorený na testovacie účely – TatraTech demo.")
    c.save()
def write_xml(v,path):
    s=v['sup']; base,vat,tot,stated=totals(v)
    lines=''.join(f"""
  <cac:InvoiceLine><cbc:ID>{i+1}</cbc:ID><cbc:InvoicedQuantity unitCode="C62">{l['qty']}</cbc:InvoicedQuantity><cbc:LineExtensionAmount currencyID="EUR">{D(l['qty']*l['price'])+(D(37) if v['line_err'] else 0)}</cbc:LineExtensionAmount>
    <cac:Item><cbc:Name>{l['desc']}</cbc:Name><cac:ClassifiedTaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>{v['vat']}</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:ClassifiedTaxCategory></cac:Item>
    <cac:Price><cbc:PriceAmount currencyID="EUR">{l['price']}</cbc:PriceAmount></cac:Price></cac:InvoiceLine>""" for i,l in enumerate(v['lines']))
    party=lambda p,icd,street,city: f"""<cac:Party><cbc:EndpointID schemeID="0245">{p['dic']}</cbc:EndpointID><cac:PartyName><cbc:Name>{p['name']}</cbc:Name></cac:PartyName>
      <cac:PostalAddress><cbc:StreetName>{street}</cbc:StreetName><cbc:CityName>{city[7:]}</cbc:CityName><cbc:PostalZone>{city[:6]}</cbc:PostalZone><cac:Country><cbc:IdentificationCode>SK</cbc:IdentificationCode></cac:Country></cac:PostalAddress>
      <cac:PartyTaxScheme><cbc:CompanyID>{icd}</cbc:CompanyID><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:PartyTaxScheme>
      <cac:PartyLegalEntity><cbc:RegistrationName>{p['name']}</cbc:RegistrationName><cbc:CompanyID>{p['ico']}</cbc:CompanyID></cac:PartyLegalEntity></cac:Party>"""
    x=f"""<?xml version="1.0" encoding="UTF-8"?>
<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2">
  <cbc:CustomizationID>urn:cen.eu:en16931:2017#compliant#urn:fdc:peppol.eu:2017:poacc:billing:3.0</cbc:CustomizationID>
  <cbc:ProfileID>urn:fdc:peppol.eu:2017:poacc:billing:01:1.0</cbc:ProfileID>
  <cbc:ID>{v['number']}</cbc:ID><cbc:IssueDate>{v['issue']}</cbc:IssueDate><cbc:DueDate>{v['due']}</cbc:DueDate>
  <cbc:InvoiceTypeCode>380</cbc:InvoiceTypeCode><cbc:Note>Fiktívny doklad – TatraTech demo</cbc:Note><cbc:TaxPointDate>{v['delivery']}</cbc:TaxPointDate>
  <cbc:DocumentCurrencyCode>EUR</cbc:DocumentCurrencyCode>
  <cac:AccountingSupplierParty>{party(s,v['icdph'],s['street'],s['city'])}</cac:AccountingSupplierParty>
  <cac:AccountingCustomerParty>{party(ME,ME['icdph'],ME['street'],ME['city'])}</cac:AccountingCustomerParty>
  <cac:PaymentMeans><cbc:PaymentMeansCode>30</cbc:PaymentMeansCode><cbc:PaymentID>{v['number']}</cbc:PaymentID><cac:PayeeFinancialAccount><cbc:ID>{v['iban']}</cbc:ID></cac:PayeeFinancialAccount></cac:PaymentMeans>
  <cac:TaxTotal><cbc:TaxAmount currencyID="EUR">{vat}</cbc:TaxAmount><cac:TaxSubtotal><cbc:TaxableAmount currencyID="EUR">{base}</cbc:TaxableAmount><cbc:TaxAmount currencyID="EUR">{vat}</cbc:TaxAmount><cac:TaxCategory><cbc:ID>S</cbc:ID><cbc:Percent>{v['vat']}</cbc:Percent><cac:TaxScheme><cbc:ID>VAT</cbc:ID></cac:TaxScheme></cac:TaxCategory></cac:TaxSubtotal></cac:TaxTotal>
  <cac:LegalMonetaryTotal><cbc:LineExtensionAmount currencyID="EUR">{base}</cbc:LineExtensionAmount><cbc:TaxExclusiveAmount currencyID="EUR">{base}</cbc:TaxExclusiveAmount><cbc:TaxInclusiveAmount currencyID="EUR">{stated}</cbc:TaxInclusiveAmount><cbc:PayableAmount currencyID="EUR">{stated}</cbc:PayableAmount></cac:LegalMonetaryTotal>{lines}
</Invoice>"""
    open(path,'w',encoding='utf-8').write(x)
import subprocess
from PIL import Image, ImageFilter
rows=[]
for v in invoices:
    slug=''.join(ch for ch in v['sup']['name'].split(' s.r.o')[0].split(' a.s')[0] if ch.isalnum() or ch==' ').strip().replace(' ','_')
    name=f"INV-{v['n']+1:03d}_{slug}"
    if v['fmt']=='xml': fn=f'incoming/xml/{name}.xml'; write_xml(v,f'{OUT}/{fn}')
    else:
        fn=f"incoming/{'scan' if v['fmt']=='scan' else 'pdf'}/{name}{'_SCAN' if v['fmt']=='scan' else ''}.pdf"
        draw_pdf(v,f'{OUT}/{fn}')
        if v['fmt']=='scan':
            tmp='/tmp/scanpage'; subprocess.run(['pdftoppm','-r','110','-png','-singlefile',f'{OUT}/{fn}',tmp],check=True)
            im=Image.open(tmp+'.png').convert('L').rotate(random.uniform(-1.6,1.6),expand=True,fillcolor=245)
            im=im.filter(ImageFilter.GaussianBlur(0.6)); im=Image.eval(im,lambda p: min(255,p+random.randint(0,12)) if p>200 else p)
            im.convert('RGB').save(f'{OUT}/{fn}','PDF',resolution=110)
    base,vat,tot,stated=totals(v)
    rows.append([os.path.basename(fn),v['fmt'],v['sup']['name'],v['number'],v['issue'],v['due'],base,v['vat'],vat,stated,v['sup']['cc'],v['sup']['acc'],';'.join(v['issues']) or 'OK',v.get('dup_of','') if v.get('dup_of','')=='' else f"INV-{v['dup_of']+1:03d}"])
with open(f'{OUT}/expected/expected_incoming.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['file','format','supplier','invoice_number','issue_date','due_date','net','vat_rate','vat','stated_total','expected_cost_center','expected_account','expected_issues','duplicate_of']); w.writerows(rows)
# ---------- receivables ----------
CUS=[('AutoParts Trnava s.r.o.','reliable'),('Mestský podnik služieb Trnava','reliable'),('Tech Hub Bratislava s.r.o.','reliable'),('Agro Záhorie a.s.','slightly_late'),('BuildStav Nitra s.r.o.','slightly_late'),('Stavebniny Váh s.r.o.','chronic_late'),('Gastro Trnava s.r.o.','chronic_late'),('EuroFix s.r.o.','deteriorating'),('Komfort Okná s.r.o.','deteriorating'),('Danubia Logistics s.r.o.','reliable'),('MetalForm Senica s.r.o.','slightly_late'),('Pivovar Hlohovec s.r.o.','new_customer')]
custs=[]
with open(f'{OUT}/master/customers.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['customer','ico','ic_dph','email','payment_terms_days','profile_hidden_for_test'])
    for i,(nm,pr) in enumerate(CUS):
        ico=f'{random.randint(30000000,54999999)}'; dic=f'20{random.randint(10000000,99999999)}'
        em='billing@'+nm.split()[0].lower().replace('ý','y').replace('ž','z').replace('í','i')+'.example'
        custs.append(dict(name=nm,profile=pr,ico=ico,email=em,terms=random.choice([14,30])))
        w.writerow([nm,ico,'SK'+dic,em,custs[-1]['terms'],pr])
TODAY=dt.date(2026,12,22)
ar=[]; k=1
for c in custs:
    months=range(12) if c['profile']!='new_customer' else range(10,12)
    for m in months:
        for _ in range(random.choice([1,1,2])):
            issue=dt.date(2026,1,1)+dt.timedelta(days=m*30+random.randint(0,25))
            if issue>TODAY-dt.timedelta(days=3): continue
            due=issue+dt.timedelta(days=c['terms']); amt=D(random.uniform(400,9000))
            p=c['profile']
            if p=='reliable': late=random.choice([-3,-1,0,0,1,2])
            elif p=='slightly_late': late=random.randint(2,12)
            elif p=='chronic_late': late=random.randint(20,65)
            elif p=='deteriorating': late=int(max(0,(m-5))*random.uniform(4,9))+random.randint(0,3)
            else: late=random.randint(0,5)
            paid=due+dt.timedelta(days=late)
            if paid>TODAY: paid=None
            ar.append([f'FV2026{k:04d}',c['name'],c['email'],issue,due,amt,paid or '',amt if paid else '']); k+=1
with open(f'{OUT}/receivables/issued_invoices_2026.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['invoice_number','customer','customer_email','issue_date','due_date','amount_eur','paid_date','paid_amount_eur']); w.writerows(ar)
openinv=[r for r in ar if r[6]=='']
# bank statement: payments in last week for some open invoices (+ partial + unknown)
bank=[]
for r in random.sample(openinv,min(6,len(openinv))):
    amt=r[5] if random.random()>0.25 else D(r[5]*Decimal('0.5'))
    bank.append([ (TODAY-dt.timedelta(days=random.randint(0,4))).isoformat(), amt, r[1], iban('0200',random.randint(1000000000,4999999999)), r[0][2:], f'Úhrada FA {r[0]}'])
bank.append([(TODAY-dt.timedelta(days=1)).isoformat(),D(1250),'Neznámy platiteľ s.r.o.',iban('0900',1234567890),'','platba'])
with open(f'{OUT}/bank/bank_statement_2026-12.csv','w',newline='',encoding='utf-8') as f:
    w=csv.writer(f); w.writerow(['booking_date','amount_eur','counterparty','counterparty_iban','variable_symbol','message']); w.writerows(bank)
print('incoming',len(invoices),'AR',len(ar),'open',len(openinv),'bank',len(bank))
