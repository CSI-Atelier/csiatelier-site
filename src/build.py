#!/usr/bin/env python3
"""Builds the CSI Atelier site from src/ into docs/. See README.md.
  python3 src/build.py             the live site
  python3 src/build.py --staging   the review copy, hidden from search engines"""
import glob,json,os,shutil,sys,html as H
from datetime import date
from PIL import Image,ImageOps
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.environ.get('OUT') or os.path.join(HERE,'..','docs')
STAGING='--staging' in sys.argv
EXT='.html' if '--html' in sys.argv else ''      # --html: preview hosts without clean addresses
S='https://csiatelier.com/';FORM='https://formspree.io/f/mgaydqjn';TODAY=date.today().isoformat()
if not STAGING and 'FORM_ID' in FORM: sys.exit('Set the Formspree address in FORM before building the live site.')
load=lambda n:json.load(open(f'{HERE}/content/{n}.json',encoding='utf-8'))
W=load('works');SECTIONS=[(k,t,load(k)) for k,t in(('exhibitions','Exhibitions'),('essays','Essays'),('press','Press'),('placements','Placements'))]
shutil.rmtree(OUT,ignore_errors=True);shutil.copytree(f'{HERE}/assets',f'{OUT}/assets',ignore=shutil.ignore_patterns('style.css'))
e=lambda s:H.escape(s,quote=True)
# Photographs: every file is rewritten from pixels only, so no EXIF, GPS or author data is published
WIDTHS=(240,360,480,800,1200);sizes={};SRC={}
os.makedirs(f'{OUT}/images')
for p in sorted(glob.glob(f'{HERE}/photographs/*.jpg')):
    n=os.path.basename(p)[:-4];im=Image.open(p);raw=not im.getexif() and not [k for k in im.info if k not in('jfif','jfif_version','jfif_unit','jfif_density','dpi','progressive','progression')]
    if raw: shutil.copy(p,f'{OUT}/images/{n}.jpg')
    im=ImageOps.exif_transpose(im)
    if im.info.get('icc_profile'):
        from PIL import ImageCms;import io
        im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(im.info['icc_profile'])),ImageCms.createProfile('sRGB'),outputMode='RGB')
    im=im.convert('RGB');im.info={}
    if not raw: im.save(f'{OUT}/images/{n}.jpg',quality=92,progressive=True,optimize=True)
    sizes[n]=im.size;SRC[n]=[]
    for w in [x for x in WIDTHS if x<im.width*.92]+[im.width]:
        t=im if w==im.width else im.resize((w,round(im.height*w/im.width)),Image.LANCZOS)
        t.save(f'{OUT}/images/{n}-{w}.webp',quality=80 if w<=360 else 88,method=6);SRC[n].append(w)
def share(n):   # 1200 x 630 sharing image: the whole painting on ivory, never cropped
    im=Image.open(f'{OUT}/images/{n}.jpg').convert('RGB');im=ImageOps.contain(im,(1080,550),Image.LANCZOS)
    c=Image.new('RGB',(1200,630),(244,241,236));c.paste(im,((1200-im.width)//2,(630-im.height)//2));c.save(f'{OUT}/images/{n}-share.jpg',quality=90)
def img(b,n,alt,first=False,at='100vw'):
    w,h=sizes[n];ss=', '.join(f'{b}images/{n}-{x}.webp {x}w' for x in SRC[n])
    return f'<picture><source type="image/webp" srcset="{ss}" sizes="{at}"><img src="{b}images/{n}.jpg" width="{w}" height="{h}" alt="{e(alt)}" '+('fetchpriority="high"' if first is True else 'loading="lazy"' if not first else 'decoding="async"')+'></picture>'
def zoom(b,n,alt,cap,first=False,at='100vw'): return f'<button class="zoom" type="button" data-view="{b}images/{n}.jpg" data-cap="{e(cap)}" data-alt="{e(alt)}" aria-label="Enlarge {e(cap)}">{img(b,n,alt,first,at)}</button>'
def wl(b,w): return f'{b}works/{w["slug"]}{EXT}'
def idx(b,k): return b+k+('/index.html' if EXT else '/')
def home(b): return b+'index.html' if EXT else (b or './')
priv=lambda w:w['status']=='private'
status=lambda w:'Private collection' if priv(w) else 'Available by inquiry'
alt=lambda w:w['alt']
# Dimensions are always height x width, computed from the numbers in works.json
inches=lambda w:f"{w['height_in']} × {w['width_in']} in"
cm=lambda w:f"{w['height_cm']} × {w['width_cm']} cm"
for w in W:   # stop the build if a photograph's shape contradicts its stated size
    a,b_=sizes[w['image']];assert abs(a/b_/(w['width_in']/w['height_in'])-1)<.03,f"{w['title']}: photograph and dimensions disagree"
for w in W: share(w['image'])
tall=lambda w:w['height_in']>w['width_in']
ORG={'@type':'Organization','@id':S+'#atelier','name':'CSI Atelier','url':S,'logo':S+'assets/img/logo.jpg','image':S+'assets/img/og.jpg','email':'inquiry@csiatelier.com','description':'An independent contemporary art atelier presenting original large-format abstract paintings.','sameAs':['https://www.instagram.com/csiatelier/']}
def art(w):
    q=lambda v:{'@type':'QuantitativeValue','value':v,'unitCode':'INH'}
    d={'@type':'VisualArtwork','@id':S+f'works/{w["slug"]}#work','name':w['title'],'url':S+f'works/{w["slug"]}','description':' '.join(w['text']),'artform':'Painting','artMedium':'Acrylic','artworkSurface':'Canvas','image':S+f'images/{w["image"]}.jpg','width':q(w['width_in']),'height':q(w['height_in']),'creator':{'@id':S+'#atelier'}}
    if w['series']: d['isPartOf']={'@type':'CreativeWorkSeries','name':w['series']}
    if w['year']: d['dateCreated']=str(w['year'])
    if w['reference']: d['identifier']=w['reference']
    return d
CSS=open(f'{HERE}/assets/style.css').read()   # placed in each page, so nothing blocks the first view
MAP=[];PICS={}
def page(path,title,desc,body,cur='',og='',graph=None,index=True,kind='website',ogalt=W[1]['alt']):
    b='../'*path.count('/') if path!='404' else '/'
    file=(path+'index' if path=='' or path.endswith('/') else path)+'.html';url=S+path
    nav=''.join(f'<a href="{u}"'+(' aria-current="page"' if cur==t else '')+f'>{t}</a>' for t,u in(('Works',idx(b,'works')),('Atelier',b+'atelier'+EXT),('Inquire',b+'inquire'+EXT)))
    more=''.join(f'<a href="{idx(b,k)}">{t}</a>' for k,t,x in SECTIONS if x)
    meta='<meta name="robots" content="noindex">\n'
    if index:
        MAP.append(url);og=S+(f'images/{og}-share.jpg' if og else 'assets/img/og.jpg')
        meta=f'''<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}">
<meta property="og:site_name" content="CSI Atelier">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(ogalt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{og}">
'''
    if STAGING and index: meta='<meta name="robots" content="noindex">\n'+meta
    ld=f'<script type="application/ld+json">{json.dumps({"@context":"https://schema.org","@graph":[ORG]+(graph or [])},ensure_ascii=False)}</script>\n' if index else ''
    t=f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
{meta}<meta name="theme-color" content="#f4f1ec">
<link rel="icon" href="{b}assets/img/logo.jpg">
<link rel="apple-touch-icon" href="{b}assets/img/logo.jpg">
<link rel="preload" href="{b}assets/fonts/cormorant-garamond-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{b}assets/fonts/jost-latin-400-normal.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS.replace('url(fonts/',f'url({b}assets/fonts/')}</style>
{ld}</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header>
  <a href="{home(b)}" class="mark" aria-label="CSI Atelier, home">CSI ATELIER</a>
  <button class="menu-toggle" type="button" aria-expanded="false" aria-controls="site-nav">Menu</button>
  <nav id="site-nav" aria-label="Main">{nav}</nav>
</header>
<main id="main" tabindex="-1">
{body(b)}
</main>
<footer>
  <span>© CSI Atelier</span>{more}
  <a href="mailto:inquiry@csiatelier.com">inquiry@csiatelier.com</a>
  <a href="https://www.instagram.com/csiatelier/" rel="noopener">Instagram</a>
</footer>
<div class="lb" id="lb" role="dialog" aria-modal="true" aria-label="Enlarged view" hidden>
  <button class="close" type="button" aria-label="Close">×</button><img alt=""><div class="cap"></div>
</div>
<script src="{b}assets/site.js"></script>
</body>
</html>
'''
    os.makedirs(os.path.dirname(f'{OUT}/{file}'),exist_ok=True);open(f'{OUT}/{file}','w',encoding='utf-8').write(t)

# Homepage: one continuous exhibition
LAY={'transmission-no-01':'wide','transmission-no-02':'wide','momentum-no-01':'wide','momentum-no-02':'right','axis-no-01':'left'}
def home_body(b):
    f=W[0]
    o=f'''<div class="hero">
  <div class="words"><h1>CSI<br>ATELIER</h1><p class="lead">Original contemporary works.</p><p>Large-format abstract paintings exploring gesture, structure and material.</p><a class="link" href="#works">View works</a></div>
  <a class="piece" href="{wl(b,f)}">{img(b,f['image'],alt(f),True,'(max-width:820px) 38vw, 32vh')}</a>
  <div class="label"><h2><a href="{wl(b,f)}">{f['title']}</a></h2><p>{f['medium']}<br>{inches(f)}<br>{cm(f)}<br>{status(f)}</p></div>
</div>
<section class="intro-works" id="works"><h2>Works</h2><p>A selection of original, large-format contemporary paintings from the Transmission, Momentum and AXIS series.</p></section>
'''
    for w in W[1:]:
        k=LAY.get(w['slug'],'right' if tall(w) else 'wide')
        o+=f'''<section class="room {k}" style="--r:{sizes[w['image']][0]/sizes[w['image']][1]:.4f}">
  <a class="pic fade" href="{wl(b,w)}" tabindex="-1">{img(b,w['image'],alt(w),at='(max-width:820px) 100vw, 66vw' if k in('left','right') else '88vw')}</a>
  <div class="plate"><h3><a href="{wl(b,w)}">{w['title']}</a></h3><p>{w['medium']}<br>{inches(w)} · {cm(w)}<br>{status(w)}</p></div>
</section>
'''
    return o+f'''<section class="dark statement" id="atelier">
  <h2>Atelier</h2>
  <div><p class="big">CSI Atelier is an independent contemporary art practice devoted to original works of architectural scale.</p>
  <p class="big">The identity of the artist remains private, allowing attention to rest entirely on the work.</p>
  <a class="link" href="{b}atelier{EXT}">The practice</a></div>
</section>
<section class="ask" id="inquire"><h2>Private inquiry</h2><p>For acquisition inquiries, curatorial correspondence and professional placement, please contact the atelier.</p><a class="link" href="{b}inquire{EXT}">Inquire</a></section>'''
page('','CSI Atelier | Original Contemporary Abstract Paintings','Discover CSI Atelier, an independent contemporary art atelier presenting original large-format abstract paintings and singular works available by private inquiry.',home_body,
     graph=[{'@type':'WebSite','@id':S+'#site','name':'CSI Atelier','url':S,'inLanguage':'en','publisher':{'@id':S+'#atelier'}}])

# Works: the catalogue
SER=load('series')
def works_body(b):
    hang=[w for w in W if not tall(w)];mid=[w for w in W if tall(w)]
    h=len(hang)//2;order=hang[:h]+mid+hang[h:];total=sum(w['width_in'] for w in W)+14*(len(W)-1)
    o='<section class="top"><h1>Works</h1><p>Each work is singular, presented in its entirety and available by inquiry where indicated.</p></section>\n'
    o+=f'<section class="wall" aria-labelledby="scale"><h2 class="note" id="scale">Works shown to scale with one another</h2><ul class="run" style="--total:{total};--tallest:{max(w["height_in"] for w in W)}">'
    o+=''.join(f'<li><a href="{wl(b,w)}"><span class="hang" style="--w:{w["width_in"]}">{img(b,w["image"],"","eager","(max-width:820px) 26vw, 16vw")}</span><span class="id">{w["title"]}<small>{inches(w)}</small></span></a></li>' for w in order)
    o+='</ul></section>\n'
    tile=lambda w:f'<a class="tile" href="{wl(b,w)}">{img(b,w["image"],alt(w),at="(max-width:820px) 88vw, 44vw")}<h3>{w["title"]}</h3><p>{w["medium"]}<br>{inches(w)} · {cm(w)}<br>{status(w)}</p></a>'
    for t,x,ws in [(s['name'],s['text'],[w for w in W if w['series']==s['name']]) for s in SER]+[('Private collection','',[w for w in W if priv(w)])]:
        if ws: o+=f'<section class="group"><div class="gh"><h2>{t}</h2><p>{x}</p></div><div class="tiles n{min(len(ws),2)}">'+''.join(map(tile,ws))+'</div></section>\n'
    return o
page('works/','Works | CSI Atelier','The CSI Atelier catalogue: original large-format acrylic paintings on canvas, from abstract expression to geometric abstraction.',works_body,'Works',
     graph=[{'@type':'CollectionPage','name':'Works','url':S+'works/','mainEntity':{'@type':'ItemList','itemListElement':[{'@type':'ListItem','position':i+1,'url':S+'works/'+w['slug'],'name':w['title']} for i,w in enumerate(W)]}}])

for i,w in enumerate(W):
    p,n=W[i-1],W[(i+1)%len(W)]
    def body(b,w=w,p=p,n=n):
        rows=([('Series',w['series'])] if w['series'] else [])+([('Year',w['year'])] if w['year'] else [])+[('Medium',w['medium']),('Dimensions',f'{inches(w)}<br>{cm(w)}<br><span>Height × width</span>')]+([('Reference',w['reference'])] if w['reference'] else [])+[('Status',status(w))]
        cta='' if priv(w) else f'<a class="link" href="{b}inquire{EXT}#{w["slug"]}">Inquire about this work</a>'
        figs=''.join(f'<figure>{zoom(b,v["image"],v["alt"],w["title"]+", "+v["caption"].lower(),at="(max-width:820px) 88vw, 50vw")}<figcaption>{v["caption"]}</figcaption></figure>' for v in w['views'])
        note=next((s['text'] for s in SER if s['name']==w['series']),'')
        return f'''<section class="view {'tall' if tall(w) else 'wide'}" style="--r:{sizes[w['image']][0]/sizes[w['image']][1]:.4f}">{zoom(b,w['image'],alt(w),w['title'],True,'(max-width:820px) 88vw, 72vh' if tall(w) else '88vw')}</section>
<section class="about"><div><h1>{w['title']}</h1>{''.join(f'<p>{x}</p>' for x in w['text'])}{cta}</div>
<dl>{''.join(f'<div><dt>{x}</dt><dd>{y}</dd></div>' for x,y in rows)}</dl></section>
<section class="figs c{len(w['views'])}" aria-label="Details">{figs}</section>
{f'<section class="serie"><h2>The {w["series"]} series</h2><p>{note}</p></section>' if note else ''}
<nav class="pn" aria-label="More works"><a href="{wl(b,p)}"><small>Previous</small>{p['title']}</a><a href="{idx(b,'works')}" class="all">All works</a><a href="{wl(b,n)}"><small>Next</small>{n['title']}</a></nav>'''
    PICS[S+'works/'+w['slug']]=[w['image']]+[v['image'] for v in w['views']]
    page('works/'+w['slug'],w['seo_title'],w['seo_description'],body,'Works',og=w['image'],ogalt=w['alt'],
         graph=[art(w),{'@type':'BreadcrumbList','itemListElement':[{'@type':'ListItem','position':1,'name':'Works','item':S+'works/'},{'@type':'ListItem','position':2,'name':w['title'],'item':S+'works/'+w['slug']}]}])

share('csi-atelier-transmission-01-detail')
page('atelier','Atelier | CSI Atelier','CSI Atelier is an independent contemporary art practice devoted to original abstract paintings of architectural scale. The artist remains anonymous.',lambda b:f'''<section class="split"><div><h1>Atelier</h1>
<p class="big">CSI Atelier is an independent contemporary art practice devoted to original works of architectural scale.</p></div>
<div class="cut">{img(b,'csi-atelier-transmission-01-detail','Detail of Transmission No. 01: poured paint and the CSI signature on canvas.',True,'(max-width:820px) 100vw, 42vw')}</div></section>
<section class="dark practice"><h2>The practice</h2><div>
<p>The practice explores the relationship between gesture, structure and material, moving between expressive abstraction and geometric composition. Color, movement, surface and negative space form a visual language in which control and chance coexist.</p>
<p>Working across distinct bodies of work, the atelier approaches each painting as a singular composition rather than a repetition or edition.</p>
<p>The identity of the artist remains private, allowing attention to rest entirely on the work.</p>
<p>Works are presented to collectors, curators, galleries, art consultants and architectural practices through direct correspondence.</p></div></section>
<section class="practice placement"><h2>Acquisition and placement</h2><div>
<p>Each work is original and singular. No editions or reproductions are produced.</p>
<p>Certificates of authenticity accompany original works.</p>
<p>Acquisition, professional placement and international shipping arrangements are handled through private correspondence.</p>
<a class="link" href="{b}inquire{EXT}">Inquire</a></div></section>''','Atelier',og='csi-atelier-transmission-01-detail')

opts=''.join(f'<option data-slug="{w["slug"]}">{w["title"]}</option>' for w in W if not priv(w))
page('inquire','Inquire | CSI Atelier','Correspondence with CSI Atelier for private collectors, galleries, curators, art advisors, architects, interior design practices and press.',lambda b:f'''<section class="split"><div><h1>Private inquiry</h1>
<p class="intro">For acquisition inquiries, curatorial correspondence and professional placement, please contact the atelier.</p>
<p class="intro">Inquiries from private collectors, galleries, curators, art advisors, architects and interior design practices are welcome.</p>
<form action="{FORM}" method="POST" name="inquiry" data-next="{b}thank-you{EXT}">
<input type="hidden" name="_subject" value="New private inquiry — CSI Atelier">
<p class="hidden"><label>Leave blank <input name="_gotcha" tabindex="-1" autocomplete="off"></label></p>
<div><label for="n">Name</label><input id="n" name="name" autocomplete="name" required aria-describedby="n-e"><p class="err" id="n-e"></p></div>
<div><label for="e">Email</label><input id="e" type="email" name="email" autocomplete="email" required aria-describedby="e-e"><p class="err" id="e-e"></p></div>
<div><label for="o">Organization <span>(optional)</span></label><input id="o" name="organization" autocomplete="organization"></div>
<div><label for="l">Country or location <span>(optional)</span></label><input id="l" name="location"></div>
<div><label for="t">Nature of inquiry</label><select id="t" name="nature_of_inquiry"><option>Private acquisition</option><option>Gallery or curatorial inquiry</option><option>Professional placement</option><option>Press and editorial</option><option>General correspondence</option></select></div>
<div><label for="w">Work of interest</label><select id="w" name="work_of_interest"><option>No specific work</option>{opts}</select></div>
<div class="full"><label for="m">Message</label><textarea id="m" name="message" required aria-describedby="m-e"></textarea><p class="err" id="m-e"></p></div>
<button class="btn" type="submit">Send inquiry</button>
<p class="full" id="form-error" role="alert" hidden>Your inquiry could not be sent. Please try again, or write to <a href="mailto:inquiry@csiatelier.com">inquiry@csiatelier.com</a>.</p>
</form>
<p class="contact">Karina Marchetti<br>Directrice, CSI Atelier<br><a href="mailto:inquiry@csiatelier.com">inquiry@csiatelier.com</a></p></div>
<div class="cut">{img(b,'csi-atelier-axis-01-detail','Detail of AXIS No. 01: black and off-white planes meeting at fine white lines.',True,'(max-width:820px) 100vw, 42vw')}</div></section>''','Inquire')

for k,t,items in SECTIONS:
    if not items: continue
    items=sorted(items,key=lambda x:x['date'],reverse=True);nice=lambda d:f'{date.fromisoformat(d):%B} {date.fromisoformat(d).day}, {d[:4]}'
    page(k+'/',f'{t} | CSI Atelier',f'{t} from CSI Atelier.',lambda b:f'<section class="top"><h1>{t}</h1></section><section class="list">'+''.join(f'<a href="{x["slug"]}{EXT}"><h2>{e(x["title"])}</h2><p>{e(x["summary"])}</p><time datetime="{x["date"]}">{nice(x["date"])}</time></a>' for x in items)+'</section>')
    for x in items:
        page(f'{k}/{x["slug"]}',f'{x["title"]} | CSI Atelier',x['summary'],lambda b:f'<article class="text"><h1>{e(x["title"])}</h1><time datetime="{x["date"]}">{nice(x["date"])}</time>'+(img(b,x['image'],x.get('image_alt',''),True,'(max-width:820px) 88vw, 44em') if x.get('image') else '')+''.join(f'<p>{e(q)}</p>' for q in x['body'])+'</article>',og=share(x['image']) or x['image'] if x.get('image') else '',kind='article',
             graph=[{'@type':'Article' if k=='essays' else 'ExhibitionEvent','headline' if k=='essays' else 'name':x['title'],'datePublished' if k=='essays' else 'startDate':x['date'],'url':S+f'{k}/{x["slug"]}'}])
msg=lambda t,l,u:lambda b:f'<section class="msg"><h1 class="big">{t}</h1><a class="link" href="{u(b)}">{l}</a></section>'
page('thank-you','CSI Atelier','',lambda b:f'<section class="msg"><h1 class="big" id="sent" hidden>Thank you for your correspondence. Your inquiry has been received by CSI Atelier.</h1><p class="big" id="unsent">To contact the atelier, please use the inquiry page.</p><a class="link" href="{b}inquire{EXT}">Private inquiry</a><a class="link" href="{home(b)}">Return to the exhibition</a></section>',index=False)
page('404','Page not found | CSI Atelier','',msg('This page could not be found.','Return to works',lambda b:idx(b,'works')),index=False)
for old,new in load('redirects').items():   # changed addresses: {"old/path": "new/path"}
    os.makedirs(os.path.dirname(f'{OUT}/{old}.html') or OUT,exist_ok=True)
    open(f'{OUT}/{old}.html','w').write(f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>CSI Atelier</title><link rel="canonical" href="{S}{new}"><meta http-equiv="refresh" content="0; url={S}{new}"><a href="{S}{new}">CSI Atelier</a></html>')
os.makedirs(f'{OUT}/img');[shutil.copy(f'{HERE}/assets/img/{x}.jpg',f'{OUT}/img/') for x in('logo','og')]   # addresses used before the rebuild
open(f'{OUT}/.nojekyll','w').close();open(f'{OUT}/robots.txt','w').write(f'User-agent: *\nAllow: /\n\nSitemap: {S}sitemap.xml\n')
open(f'{OUT}/sitemap.xml','w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n'+''.join(f'  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod>'+''.join(f'<image:image><image:loc>{S}images/{n}.jpg</image:loc></image:image>' for n in PICS.get(u,[]))+'</url>\n' for u in MAP)+'</urlset>\n')
print(len(MAP),'pages')

open(OUT+'/CNAME','w').write('csiatelier.com')   # tells GitHub Pages which domain this is
