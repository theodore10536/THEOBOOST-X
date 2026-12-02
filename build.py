import platform, subprocess, sys
from pathlib import Path
base=Path(__file__).resolve().parent
(base/'build').mkdir(exist_ok=True)
name='TheoBoost-X-'+platform.system()+'-'+platform.machine()
subprocess.check_call([sys.executable,'-m','PyInstaller','--noconfirm','--clean','--onefile','--windowed','--name',name,'--distpath',str(base/'dist'),'--workpath',str(base/'build'),'--specpath',str(base/'build'),str(base/'booster.py')],cwd=base)
