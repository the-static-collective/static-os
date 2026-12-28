import argparse,json
from pathlib import Path as P
from recording import Room,load_session,restore_session,export_session
def main():
 p=argparse.ArgumentParser();p.add_argument('--home',type=P,required=True);s=p.add_subparsers(dest='op',required=True)
 a=s.add_parser('enroll');a.add_argument('binaries',type=P);a.add_argument('models',type=P);a.add_argument('--confirm',action='store_true')
 a=s.add_parser('submit');a.add_argument('packet',type=P);a.add_argument('--confirm',action='store_true')
 for n in ('run','cancel','job','reconcile'):
  a=s.add_parser(n);a.add_argument('id');a.add_argument('--confirm',action='store_true')
 a=s.add_parser('restore');a.add_argument('archive',type=P);a.add_argument('--confirm',action='store_true')
 a=s.add_parser('export');a.add_argument('id');a.add_argument('archive',type=P);a.add_argument('--confirm',action='store_true')
 a=p.parse_args();r=Room(a.home)
 if a.op=='enroll':r.enroll(a.binaries,a.models,a.confirm);o={'enrolled':True}
 elif a.op=='submit':o=r.native_submit(json.loads(a.packet.read_text()),a.confirm)
 elif a.op=='run':o=r.run(a.id,a.confirm)
 elif a.op=='cancel':
  if not a.confirm:raise ValueError('Confirm')
  o=r.cancel(a.id)
 elif a.op=='job':o=r.job(a.id)
 elif a.op=='reconcile':o=r.reconcile(a.id,a.confirm)
 elif a.op=='restore':o=restore_session(a.archive,r,a.confirm)
 elif a.op=='export':
  if not a.confirm:raise ValueError('Confirm')
  m,f,_=load_session(r,a.id);o=export_session(m,f,a.archive)
 print(json.dumps(o,indent=2))
if __name__=='__main__':main()
