import struct,sys,importlib
from .panel import *
def run():
    require(sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and Path(sys.executable).resolve()==(ROOT/'.venv_nt10k/Scripts/python.exe').resolve(),'interpreter')
    for k in ['archive','test_run','panel','dictionary','models','supplement','uncertainty','econ','status','tables','figures','report','checks','release']:
        print('Running',k,flush=True)
        importlib.import_module('professor.'+k).run()
if __name__=='__main__':run()

