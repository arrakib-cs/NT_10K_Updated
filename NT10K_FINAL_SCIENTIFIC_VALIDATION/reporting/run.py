from .common import *
import subprocess,time
def run():
    pinned()
    env=dict(os.environ,PYTHONUTF8='1',MPLCONFIGDIR=str(OUT/'local/mpl'))
    records=[]
    for name in ['build','chart','preview','tests','release']:
        start=time.perf_counter()
        r=subprocess.run([sys.executable,'-B','-u','-m',OUT.name+'.reporting.'+name],env=env,capture_output=True)
        write('local/'+name+'.log',r.stdout+r.stderr)
        records.append(dict(stage=name,seconds=time.perf_counter()-start,exit_code=r.returncode))
        write('local/execution.csv',csvbytes(records))
        print(name,r.returncode,flush=True)
        if r.returncode:
            print((r.stdout+r.stderr).decode('utf8',errors='replace')[-1600:])
            raise RuntimeError(name)
    print((OUT/'Verified_packages.csv').read_text())
if __name__=='__main__':run()
