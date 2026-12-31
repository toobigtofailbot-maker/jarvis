"""Read-only source locator, not a WP validator or authorization mechanism."""
import argparse,pathlib,subprocess,json,hashlib,re
def locate(root,expected=None):
    root=pathlib.Path(root).resolve()
    def git(*args):
        p=subprocess.run(['git','--no-optional-locks','-C',str(root),*args],capture_output=True,text=True)
        return p.stdout.strip() if p.returncode==0 else None
    top=git('rev-parse','--show-toplevel')
    remote=git('config','--get','remote.origin.url') or ''
    match=re.fullmatch(r'(?:https://github\.com/|ssh://git@github\.com/|git@github\.com:)toobigtofailbot-maker/(polymarket-strategy-lab|crypto-perp-wedge)(?:\.git)?/?',remote)
    name=({'polymarket-strategy-lab':'polymarket','crypto-perp-wedge':'cpw'}.get(match[1]) if match else None)
    if not top or not name or (expected and name!=expected):return {'status':'STOP_REPO_IDENTITY_UNCONFIRMED','authority_granted':False}
    config=json.loads((pathlib.Path(__file__).resolve().parents[1]/'references/routes.json').read_text())
    if config['repo_only'] and name!=config['repo_only']:return {'status':'STOP_WRONG_REPOSITORY','repo':name,'authority_granted':False}
    top=pathlib.Path(top).resolve();docs=[]
    for rel in config['routes'][name]:
        p=top/rel
        if p.is_symlink() or not p.resolve().is_relative_to(top):continue
        if p.is_file():docs.append({'path':rel,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
    missing=[p for p in config['routes'][name] if not (top/p).is_file() or (top/p).is_symlink() or not (top/p).resolve().is_relative_to(top)]
    return {'status':'SOURCE_LOCATED' if not missing else 'SOURCE_MISSING','repo':name,'head':git('rev-parse','HEAD'),'working_tree':git('status','--porcelain=v1'),'sources':docs,'missing':missing,'authority_granted':False,'ready_for_implementation':'NOT_EVALUATED','native_checks':config['native_checks'][name],'native_checks_executed':False}
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--repo-root',default='.');a.add_argument('--expected-repo',choices=['polymarket','cpw']);v=a.parse_args();result=locate(v.repo_root,v.expected_repo);print(json.dumps(result,indent=2));raise SystemExit(0 if result['status']=='SOURCE_LOCATED' else 2)
