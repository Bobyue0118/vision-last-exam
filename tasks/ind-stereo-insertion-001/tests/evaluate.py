import argparse,json
from pathlib import Path
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gt',type=Path,required=True);ap.add_argument('--pred',type=Path,required=True);ap.add_argument('--reward',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();res={'reward':0,'valid_format':False}
 try:
  g=json.loads(a.gt.read_text());p=json.loads(a.pred.read_text());
  if set(p)!={'trials'} or set(p['trials'])!=set(g['trials']):raise ValueError('keys')
  rows={};hits=0
  for k,t in g['trials'].items():
   r=p['trials'][k];ok=set(r)=={'hole','hand','contact_frame','depth_mm'} and r['hole']==t['hole'] and r['hand']==t['hand'] and type(r['contact_frame'])is int and abs(r['contact_frame']-t['contact_frame'])<=2 and abs(float(r['depth_mm'])-t['depth_mm'])<=3;hits+=ok;rows[k]={'passed':bool(ok)}
  res={'reward':int(hits==len(g['trials'])),'valid_format':True,'local_passes':hits,'per_query':rows}
 except Exception as e:res={'reward':0,'valid_format':False,'error':str(e)[:120]}
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(res));a.reward.write_text(str(res['reward']))
if __name__=='__main__':main()
