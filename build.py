"""Create the synthetic PDFs and compile a file:// compatible demo."""
import json,re,sys,base64
from pathlib import Path
import pymupdf as pdf

def examples():
    for year,values in [(2023,[36,29,41]),(2024,[42,35,48]),(2025,[58,39,52])]:
        doc=pdf.open()
        for i,(metric,unit,nums) in enumerate([('Revenue','INR crore',values),('Orders','thousand',[n*3+2 for n in values])]):
            page=doc.new_page(width=560,height=420)
            ink=(.06,.18,.25)
            def label(x,y,t,size=13,font='helv'):
                page.insert_text((x,y),t,fontsize=size,fontname=font,color=ink)
            label(38,41,f'FIELDWORK    /    Annual report {year}      +      Synthetic data',11)
            label(38,90,metric+' by state',28,'hebo')
            label(38,121,f'Year {year}   |   {metric} ({unit})')
            for j,(state,n) in enumerate(zip(['Punjab','Kerala','Assam'],nums)):
                y=178+j*55
                label(40,y,state)
                if i:
                    w=n*1.7
                    page.draw_rect((134,y-16,134+w,y+3),color=None,fill=(.06,.5,.47))
                    label(145+w,y,str(n))
                else:
                    label(390,y,str(n),14,'hebo')
                    page.draw_line((38,y+12),(510,y+12),color=(.7,.8,.8))
            label(38,365,'Excludes returns. Domestic operations only.',11)
            label(474,365,str(i+9),11)
        doc.save(f'data/Annual-{year}.pdf',no_new_id=True)

def native(path):
    with pdf.open(path) as doc:
        for i,p in enumerate(doc):
            text=p.get_text()
            h=re.search(r'Year (\d{4})\s*\|\s*(\w+) \((.+?)\)',text)
            if not h: continue
            year,metric,unit=h.groups()
            words=p.get_text('words')
            for x,y,x2,y2,entity,*_ in words:
                if x>90 or not entity.isalpha() or y<h_end(p,metric,unit): continue
                for a,b,c,d,val,*_ in words:
                    if abs(d-y2)<4 and a>110 and re.fullmatch(r'\d+(?:\.\d+)?',val) and not (entity=='Excludes'):
                        yield dict(file=path.name,page=i+1,folio=next((w[4] for w in words if w[0]>460 and w[1]>340),None),
                            box=[round(x),int(min(y,b))-4,round(c)+3,round(max(y2,d))+3],
                            entity=entity,year=int(year),metric=metric,unit=unit,value=float(val),
                            note=next((s for s in text.splitlines() if s.startswith('Excludes')),''),
                            kind='chart' if any(z['fill'] for z in p.get_drawings()) else 'table',reader='PDF text')

def h_end(p,m,u):
    return p.search_for(f'{m} ({u})')[0].y1

def compile_demo(rows,out):
    sources={}
    for r in rows:
        name=r['file']
        if Path(name).name!=name or not name.lower().endswith('.pdf'): raise ValueError(name)
        key=name+'#'+str(r['page'])
        if key not in sources:
            with pdf.open(Path('data')/name) as doc:
                p=doc[r['page']-1]
                sources[key]=[base64.b64encode(p.get_pixmap(matrix=pdf.Matrix(1.7,1.7)).tobytes()).decode(),p.rect.width,p.rect.height]
    payload=json.dumps([rows,sources,json.loads(Path('data/views.json').read_text())],allow_nan=False).replace('<',r'\u003c')
    html=Path('template.html').read_text(encoding='utf8').replace('/*VIEWS*/',Path('views.js').read_text(encoding='utf8')).replace('/*DATA*/',payload)
    Path(out).write_text(html,encoding='utf8')

if __name__=='__main__':
    if len(sys.argv)>1:
        compile_demo(json.loads(Path(sys.argv[1]).read_text(encoding='utf8')),'private/report.html')
    else:
        examples()
        rows=[r for f in sorted(Path('data').glob('Annual-20[2][345].pdf')) for r in native(f)]
        assert len(rows)==18,len(rows)
        Path('data/facts.json').write_text(json.dumps(rows,indent=2))
        compile_demo(rows,'demo.html')
