"""Generate the downloadable CV from the same records as the website. Requires reportlab."""
from pathlib import Path
import json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as metrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor

ROOT = Path(__file__).resolve().parents[1]
def read(key):
    return json.loads((ROOT / "content" / (key + ".json")).read_text(encoding="utf-8"))
about, people, pubs, profile = map(read, ["about", "people", "publications", "profile"])
for name, path in zip(["Text", "Bold", "Serif"], ["IBMPlexSans_400Regular", "IBMPlexSans_700Bold", "Fraunces_400Regular"]):
    metrics.registerFont(TTFont(name, str(ROOT / "CV_rafael_2026" / "fonts" / (path+".ttf"))))
W,H=A4
navy,blue,grey,gold,rule=map(HexColor,["#112239","#1C4786","#405269","#CF941B","#C5D0DD"])
left, right = 43, W-43
amount = right-left
pdf=Canvas(str(ROOT / "assets/cv/cv.pdf"),pagesize=A4,pageCompression=1,invariant=1)
pdf.setTitle("Rafael S. de Souza | Curriculum vitae")
pdf.setAuthor(profile["name"])
pdf.setSubject("Astrophysics, statistical inference and scientific computing")
missing=set()
def width(s,f,pt):
    return metrics.stringWidth(s,f,pt)
def draw(x,y,s,f="Text",pt=10,c=navy,href=None,end=False):
    s=str(s).replace('∼','~')
    missing.update(i for i in s if ord(i) not in metrics.getFont(f).face.charWidths)
    if end: x-=width(s,f,pt)
    assert x+width(s,f,pt)<=right+1, (s,x,pt)
    pdf.setFillColor(c)
    pdf.setFont(f,pt)
    pdf.drawString(x,H-y,s)
    if href:pdf.linkURL(href,(x,H-y-2,x+width(s,f,pt),H-y+pt),relative=0,thickness=0)
def line(y,x=left,stop=right,c=rule,thick=.48):
    pdf.setStrokeColor(c)
    pdf.setLineWidth(thick)
    pdf.line(x,H-y,stop,H-y)
def wrap(s,w,f="Text",p=10):
    rows=[]
    for word in s.split():
        if rows and width(rows[-1]+' '+word,f,p)<=w: rows[-1]+=' '+word
        else: rows.append(word)
    return rows
def page(label):
    global y
    if label != "Academic profile":
        pdf.showPage()
    num=pdf.getPageNumber()
    draw(left,36,profile['name'] if num!=1 else 'CURRICULUM VITAE','Bold',9.4,blue)
    draw(right,36,'JANUARY 2027' if num==1 else label.upper(),'Bold',8.6,blue,end=True)
    line(47,c=navy,thick=.8)
    line(47,stop=left+37,c=gold,thick=2.6)
    line(796)
    draw(left,814,"rafaelsdesouza.com.br","Text",9,blue,"https://rafaelsdesouza.com.br/")
    draw(right,814,f'{num:02d}',"Bold",9,blue,end=True)
    draw(W/2-33,814,"January 2027","Text",8.6,grey)
    pdf.bookmarkPage(str(num))
    pdf.addOutlineEntry(label if num < 6 else "Page "+str(num),str(num),level=0 if num < 6 else 1)
    y=80
def section(label):
    global y
    y+=8
    draw(left,y,label,"Serif",17)
    line(y+8)
    y+=26
def row(year,title,detail='',link=None,step=10):
    global y
    x=left+102
    draw(left,y,year,"Text",9.3,blue)
    for v in wrap(title,right-x,'Bold',10.25):
        draw(x,y,v,'Bold',10.25,navy,link)
        y+=13.75
    for v in wrap(detail,right-x,"Text",9.85):
        draw(x,y,v,"Text",9.85,grey)
        y+=13
    y+=step
def check():
    print(pdf.getPageNumber(),round(y))
    assert y<799
page("Academic profile")
draw(left,93,profile['name'],"Serif",34)
draw(left,119,"Astrophysicist    /    Founder of COIN    /    Chair of the ISI Astrostatistics Special Interest Group","Bold",10.6,blue)
draw(left,141,profile["email"],"Text",10,blue,"mailto:"+profile["email"])
draw(left+144,141,"ORCID  0000-0001-7207-4584","Text",10,blue,"https://orcid.org/0000-0001-7207-4584")
draw(right,141,"github.com/RafaelSdeSouza","Text",10,blue,"https://github.com/RafaelSdeSouza",True)
y=172
for s in wrap(read("home")["identity"]["biography"],amount,"Text",11.4):
    draw(left,y,s,"Text",11.4)
    y+=16
y+=10
section("Current appointments")
for a in about["current"][:3]:
    row(a["years"],a["role"],a["name"]+"  ·  "+a["detail"],a["url"],7)
section("Previous appointments")
for a in about["appointments"]:
    if a["end"]:
        row(a["years"].replace("September","Sep"),a["role"],a["institution"]+"  ·  "+a["country"],a["url"],7)
section("Education")
for a in about["education"]:
    row(a["years"],a["degree"]+"  ·  "+a["institution"],'Thesis, “'+a["thesis"]+'”',step=7)
check()
page("Leadership, funding and honours")
section("Scientific leadership")
row("Current","Chair, Astrostatistics Special Interest Group","International Statistical Institute",about["current"][-1]["url"])
row("2014–present","Founder and Co-Chair, Cosmostatistics Initiative (COIN)","I co-lead COIN with Emille Ishida and Alberto Krone-Martins. Our first research residency in Lisbon led to COSMOABC, a package for likelihood-free inference.","https://cosmostatistics-initiative.org/")
row("2016–2023","Vice-President for Development","International Astrostatistics Association")
section("Research funding as principal investigator")
row("2025–2029","Hyperspectral Image Segmentation at Scale","National Council for Scientific and Technological Development (CNPq), Brazil")
row("2021–2023","CAS Talents Programme","Chinese Academy of Sciences")
row("2021–2023","MESCAL · Multidimensional Exploration of Stellar Clusters via Automated Learning","National Natural Science Foundation of China")
row("2017–2020","Shanghai Talents Programme","Shanghai Municipality")
row("2014–2016","MTA Fellowship","Hungarian Academy of Sciences")
section("Selected honours and visiting appointments")
for a in about["recognition"]:
    if a["name"].startswith(("MTA","CAS ")):continue
    if a["kind"]=="book-award":
        row(a["year"],a["name"]+" in "+a["category"],a["title"]+". "+a["authors"]+". "+a["publisher"]+".",a["title_url"],7)
    else:
        row(a['year'],a["name"],a["detail"],a.get("url"),7)
check()
page("Teaching and mentoring")
section("Master’s courses at the University of Hertfordshire")
for a in people["teaching"]:
    row(a["years"].replace("–2024","–24")+"   Sem "+a["term"][-1],a["course"]+f'    ·    {a["enrolment"]} students',step=7)
y+=3
section("Supervision and co-supervision")
for g in people["groups"]:
    draw(left,y,g["label"].upper(),"Bold",8.9,blue)
    y+=17
    for r in g["records"]:
        school=r.get("institution") or ""
        school={"University of Hertfordshire":"Hertfordshire","University of São Paulo":"USP","Federal University of Rio Grande do Sul":"UFRGS","Shanghai Astronomical Observatory":"SHAO"}.get(school,school)
        row(r["years"],r["name"]+("  ·  "+school if school else ""),r.get("project") or r["degree"],r.get("url"),2)
    y+=5
check()
page("Selected work and service")
section("Selected talks")
row("2026","SED-based galaxy segmentation","BlueMUSE Workshop, Stockholm, Sweden")
row("2025","Spectral-based galaxy segmentation","LSST LATAM, Mexico City, Mexico")
row("2024","Galaxy classification at scale","National Institute for Space Research (INPE), Brazil")
row("2023","Astrostatistics and machine learning","Kavli Institute for Cosmology, Cambridge, United Kingdom")
section("Scientific collaboration and service")
row("Projects","COIN, MAUVE, Fink, LSST and J-PAS")
row("Refereeing","Selected journals","Astronomy & Astrophysics, Monthly Notices of the Royal Astronomical Society, Nature, New Astronomy Reviews, Physical Review Letters, PASP, ApJ, ApJL, ApJS and Astronomy and Computing.")
section("Selected contributions")
for k,detail in [
    ("deSouza2026radialpaths","arXiv preprint. Centre-dependent radial profiles for irregular sources."),
    ("deSouzaBunk2026spectropath","arXiv preprint. We use the ordering of wavelengths to describe line shapes."),
    ("2026arXiv260418812D","SAGUI groups pixels by their spectral energy distributions in multiband images."),
    ("2024arXiv241021962D","CAPIVARA groups spatial elements by the similarity of their spectra."),
    ("2021arXiv210705643K","We traced a structure across 25 star-forming regions of the Sagittarius arm.")]:
    a=next(q for q in pubs if q["id"]==k)
    row(str(a["year"]),a["title"],detail,a["links"][0]["url"],12)
check()
def pubpage():
    global y
    page("Publications and other research outputs" if pdf.getPageNumber()==4 else "Research outputs, continued")
    draw(left,y,"Publications and other research outputs","Serif",18)
    y+=21
    draw(left,y,f'{len(pubs)} records by year. Long author lists are abbreviated. Select a title to open its source or catalogue record.',"Text",9.3,grey)
    y+=29
pubpage()
for i,r in enumerate(pubs):
    names=r['authors'].split(' and ')
    authors='  ·  '.join(names) if len(names)<=4 else names[0]+' et al.'
    venue=r['venue'] or r["publisher"]
    if 'accepted for publication' in r['bibtex'].lower():venue+=' (accepted)'
    if r['type']=='book':venue=r['publisher'] or 'Cambridge University Press'
    venue=venue.replace('The Astrophysical Journals','The Astrophysical Journal Supplement Series' if 'SPICY' in r['title'] else 'The Astrophysical Journal')
    ref=', '.join(str(v) for v in [venue,r["volume"],r["pages"] or r["eid"]] if v)
    x=left+73
    title=wrap(r['title'],right-x,'Bold',10.05)
    note=wrap('   /   '.join(s for s in [authors,ref] if s),right-x,'Text',9.15)
    if y+len(title)*13.2+len(note)*11.9>792:pubpage()
    kind="Accepted" if "accepted for publication" in r["bibtex"].lower() else r["facets"][0]
    draw(left,y,r['year'],"Bold",10.2,blue)
    draw(left,y+13,{'proceeding':'Proceedings','preprint':'arXiv preprint','Accepted':'arXiv preprint'}.get(kind,kind.capitalize()),'Text',8.6,grey)
    target=next((a["url"] for a in r["links"]),None)
    for v in title:
        draw(x,y,v,"Bold",10.05,navy,target)
        y+=13.2
    for v in note:
        draw(x,y,v,"Text",9.15,grey)
        y+=11.9
    line(y-3)
    y+=14
if missing:raise ValueError(missing)
lastpage=pdf.getPageNumber()
pdf.save()
print(len(pubs),"records on",lastpage,"pages including CV")
