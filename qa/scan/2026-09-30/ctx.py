import json,glob,sys
E={}
for f in glob.glob('/home/user/FiqhLab/claims/faraid/*.jsonl'):
  for l in open(f):
    if l.strip():
      d=json.loads(l); d['_f']=f.split('/')[-1]; E[d.get('id') or ('dt:'+str(len(E)))]=d
T={}
for d in E.values():
  if d['entity']=='Text' and d['lang']=='ar': T[d['key']]=d['body']
m=sys.argv[1]
M=E[m]; print(M['_f'],M['status'],T.get(M['question_key']),M['variables'])
for d in E.values():
  if d['entity']=='Qawl' and d['masala_id']==m:
    print(' Q',d['id'],d.get('holder'),d['ruling'])
    for c in d['claims']:
      C=E[c]; print('   C',c,C['status'],C['statement'],C.get('kind'))
      for li in C['locus_ids']:
        L=E[li]; print('     L',L['page'],L['path'][-1][:40],L['excerpt'])

