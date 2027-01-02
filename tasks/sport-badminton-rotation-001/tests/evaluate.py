import argparse,json,math,stat
from pathlib import Path
def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--gt',type=Path,required=True);ap.add_argument('--pred',type=Path,required=True);ap.add_argument('--reward',type=Path,required=True);ap.add_argument('--report',type=Path,required=True);a=ap.parse_args(); res={'reward':0,'valid_format':False}
 try:
  gt=json.loads(a.gt.read_text()); p=json.loads(a.pred.read_text());
  if type(p)is not dict or set(p)!={'passes'} or type(p['passes'])is not dict or set(p['passes'])!=set(gt['passes']): raise ValueError('keys')
  hits=0; rows={}
  for k,t in gt['passes'].items():
   r=p['passes'][k]
   if set(r)!={'direction','frame','spin_rps','speed_px_s'}: raise ValueError('fields')
   ok=(r['direction']==t['direction'] and type(r['frame'])is int and abs(r['frame']-t['frame'])<=2 and abs(float(r['spin_rps'])-t['spin_rps'])<=.8 and abs(float(r['speed_px_s'])-t['speed_px_s'])<=8)
   hits+=ok;rows[k]={'passed':bool(ok)}
  res={'reward':int(hits==len(gt['passes'])),'valid_format':True,'local_passes':hits,'per_query':rows}
 except Exception as e: res={'reward':0,'valid_format':False,'error':str(e)[:120]}
 a.report.parent.mkdir(parents=True,exist_ok=True);a.report.write_text(json.dumps(res));a.reward.write_text(str(res['reward']))
if __name__=='__main__':main()
