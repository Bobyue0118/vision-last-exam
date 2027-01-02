import argparse,json
from pathlib import Path
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--gt',type=Path,required=True);ap.add_argument('--pred',type=Path,required=True);ap.add_argument('--reward',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args();res={'reward':0,'valid_format':False}
 try:
  g=json.loads(a.gt.read_text());p=json.loads(a.pred.read_text());
  if set(p)!={'attempts'} or set(p['attempts'])!=set(g['attempts']):raise ValueError('keys')
  rows={};hits=0
  for k,t in g['attempts'].items():
   r=p['attempts'][k];ok=set(r)=={'mode','contact_frame','impulse'} and r['mode']==t['mode'] and type(r['contact_frame'])is int and abs(r['contact_frame']-t['contact_frame'])<=2 and abs(float(r['impulse'])-t['impulse'])<=20;hits+=ok;rows[k]={'passed':bool(ok)}
  res={'reward':int(hits==len(g['attempts'])),'valid_format':True,'local_passes':hits,'per_query':rows}
 except Exception as e:res={'reward':0,'valid_format':False,'error':str(e)[:120]}
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(res));a.reward.write_text(str(res['reward']))
if __name__=='__main__':main()
