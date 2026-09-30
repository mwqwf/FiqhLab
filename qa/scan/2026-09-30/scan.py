# مسحٌ حتميٌّ لأنماط الخطأ في مدوّنة الفرائض (قراءةٌ فقط)
import json,glob,re,sys,collections
sys.path.insert(0,'/home/user/FiqhLab/factory')
from fiqhlab_factory.arabic import normalize
R='/home/user/FiqhLab'
E={};FILE={}
for f in glob.glob(R+'/claims/faraid/*.jsonl'):
  for i,l in enumerate(open(f)):
    if l.strip():
      d=json.loads(l); k=d.get('id') or f'_{f}_{i}'; E[k]=d; FILE[k]=f.split('/')[-1]
T={d['key']:d['body'] for d in E.values() if d['entity']=='Text' and d['lang']=='ar'}
STORE={s:[json.loads(l) for l in open(f'{R}/factory/store/{s}.jsonl')] for s in ('al-mughni','bidayat-al-mujtahid')}
def pagetext(src,page):
  return [s for s in STORE[src] if s['page']==page and s.get('origin','author')=='author']
POS={'THABIT','JAIZ','WAJIB','SAHIH','SHART','SABAB'}
rows=[]
for q in E.values():
  if q['entity']!='Qawl': continue
  m=E.get(q['masala_id'])
  if not m or m['status']!='active': continue
  qsrc='src:al-mughni' if FILE[q['id']].startswith('al_mughni') else 'src:bidayat-al-mujtahid'
  for cid in q['claims']:
    c=E.get(cid)
    if not c or c['status']!='active': continue
    for li in c['locus_ids']:
      L=E[li]
      rows.append(dict(qawl=q['id'],claim=cid,locus=li,source=L['source_id'],page=L['page'],
        role='primary' if L['source_id']==qsrc else 'corroboration',holder=q.get('holder',''),
        hukm=q['ruling']['hukm'],question=T.get(m['question_key'],''),excerpt=L['excerpt'],masala=m['id']))
print('rows',len(rows),'claims',len({r['claim'] for r in rows}))
out=collections.defaultdict(list)
def add(p,r,reason,conf):
  out[p].append({k:r[k] for k in ('qawl','claim','locus','source','page','role','holder','hukm','question','excerpt')}|{'reason':reason,'confidence':conf})
# ١ قائل معمَّم
GEN=re.compile(r'الجمهور|جمهور|سائر|عامة|عامّة|اكثر|أكثر|الاكثر|الأكثرون|الاكثرون|الصحابة|فقهاء|اهل العلم|أهل العلم|جماعة|طائفة|الناس|العلماء|اهل |أهل ')
names=collections.Counter()
for q in E.values():
  if q['entity']=='Qawl' and q.get('holder') and not GEN.search(q['holder']):
    for t in re.split(r'\s+و|،|,',q['holder']):
      t=t.strip()
      if len(t)>=3: names[normalize(t)]+=1
NAMES=sorted(names,key=len,reverse=True)
def named(ex):
  n=normalize(ex); return sorted({x for x in NAMES if re.search(r'(^|[\sو])'+re.escape(x)+r'($|[\s،,.])',n)})
for r in rows:
  if GEN.search(r['holder']):
    nm=named(r['excerpt']); g=GEN.search(normalize(r['excerpt'])) or GEN.search(r['excerpt'])
    if len(nm)>=2 and not g:
      add('generic_holder',r,f'القائل معمَّم والمقتطف بلا لفظ تعميم ويسمّي: {"، ".join(nm)}','high' if r['role']=='primary' else 'medium')
    elif len(nm)>=2:
      add('generic_holder_weak',r,f'المقتطف فيه لفظ تعميم ويسمّي: {"، ".join(nm)}','low')
# ٢ القطبية
NEG=re.compile(r'(?:^|\s)(?:لا|لم|ليس|لن|فلا|ولا|ولم|فليس|وليس)\s+(?:\S+\s+)?(?:يرث|ترث|يرثن|يرثون|يورث|يورثون|يورثهم|يجوز|تجوز|تعول|يعول|يثبت|تثبت|يعقل|يعقلون|يجب|تجب|يصح|تصح|يحجب|تحجب|له|لها|لهم|لهما|ميراث|شيء|يسقط|يستحق)(?:\s|$|[،,.])')
EXC=re.compile(r'لا خلاف|لا نعلم|لا يختلف|لا شك|لا عبرة|لا اعلم|لا أعلم')
for r in rows:
  ex=r['excerpt']; ex2=EXC.sub(' ',ex); neg=NEG.search(ex2)
  if r['hukm'] in POS and neg:
    add('polarity',r,f'حكمٌ مثبت ({r["hukm"]}) والمقتطف فيه نفي: «{neg.group(0).strip()}»','high' if r['role']=='primary' else 'medium')
  elif r['hukm'] not in POS and not re.search(r'(?:^|\s)(?:لا|لم|ليس|لن|فلا|ولا|ولم|غير|يسقط|سقط|يحجب|حجب|منع|يمنع|باطل|بطل|فاسد|حرام|يحرم)',ex):
    add('polarity_weak',r,f'حكمٌ منفيّ ({r["hukm"]}) ولا أداة نفي/منع في المقتطف','low')
# ٣ حدّ الصفحة
for r in rows:
  src=r['source'].split(':')[1]; segs=pagetext(src,r['page']); n=normalize(r['excerpt'])
  if not segs: continue
  if src=='al-mughni':
    full=normalize('\n'.join(s['text'] for s in segs)); i=full.find(n)
    if i<0: continue
    if i<150: add('page_boundary',r,f'المقتطف يبدأ عند الحرف {i} من الصفحة (بدايتها)','medium')
    elif len(full)-(i+len(n))<150: add('page_boundary',r,f'المقتطف ينتهي قبل آخر الصفحة بـ{len(full)-(i+len(n))} حرفاً','medium')
  else:
    idx=[k for k,s in enumerate(segs) if n in normalize(s['text'])]
    if not idx: continue
    k=idx[0]; t=normalize(segs[k]['text']); i=t.find(n)
    if k==0 and i<150: add('page_boundary',r,'المقتطف في مطلع أوّل مقطعٍ من الصفحة','medium')
    elif k==len(segs)-1 and len(t)-(i+len(n))<150: add('page_boundary',r,'المقتطف في ذيل آخر مقطعٍ من الصفحة','medium')
# ٤ سؤال ذو شقّين
VERB=r'(?:يرث|ترث|يورث|يعقل|يعقلون|تثبت|يثبت|يجوز|يجب|تجب|يحجب|يصح|يلحق|يسقط|يستحق|يكون|يدخل)'
PAIR=r'(?:النكاح|التوارث|الصداق|العدة|المهر|الحد|العقل|الولاية|ولاية|النسب|الميراث|الإرث|الارث|النفقة|الحضانة|الحجب|التعصيب|الولاء|القصاص|الدية)'
seen=set()
for r in rows:
  qn=r['question']; vs=re.findall(VERB,qn); ps=set(re.findall(PAIR,qn))
  two=(len(vs)>=2 and re.search(r'\sو'+VERB,qn)) or (len(ps)>=2 and re.search(r'\sو(?:ل)?'+PAIR,qn))
  if two and ' أم ' not in qn:
    add('two_part_question',r,f'السؤال يجمع حكمين ({"، ".join(vs+sorted(ps))}) والقول بحكمٍ واحد {r["hukm"]}','medium')
# ٤ب مسائل «أيّ القيمتين» بأقوالٍ متطابقة الحكم
bym=collections.defaultdict(list)
for q in E.values():
  if q['entity']=='Qawl' and E.get(q['masala_id'],{}).get('status')=='active': bym[q['masala_id']].append(q)
for mid,qs in bym.items():
  sig=collections.defaultdict(list)
  for q in qs: sig[(q['ruling']['hukm'],json.dumps(q['ruling']['conditions'],sort_keys=True))].append(q)
  qn=T.get(E[mid]['question_key'],'')
  for k,g in sig.items():
    if len(g)>=2 and len({x['madhhab'] for x in g})>=1:
      # هل بين هذه الأقوال خلافٌ حقيقي؟ نُعلّم إن كان السؤال بـ«أم» أو المقتطفات تختلف قيمها
      for q in g:
        for r in [r for r in rows if r['qawl']==q['id']]:
          add('identical_ruling',r,f'{len(g)} أقوالٍ في المسألة بالحكم والشروط نفسها ({k[0]})؛ {"السؤال بـ«أم» — الخلاف في القيمة لا يُرمَّز" if " أم " in qn else "قد يكون تكراراً لا خلافاً"}','high' if ' أم ' in qn else 'low')
# ٥ الشذوذ
for r in rows:
  if re.search(r'شذ|شاذ',r['excerpt']):
    add('shadh',r,'المقتطف يصف القول/الرواية بالشذوذ ولا يحمل القول وسماً بذلك (rank_in_madhhab='+str(E[r['qawl']]['rank_in_madhhab'])+')','medium')
for p,v in out.items():
  json.dump(v,open(f'/tmp/claude-0/scan/{p}.json','w'),ensure_ascii=False,indent=1)
  print(p,len(v),'claims',len({x['claim'] for x in v}),collections.Counter(x['confidence'] for x in v))
