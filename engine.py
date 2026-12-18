import platform, re, shutil, subprocess, os
from pathlib import Path
import psutil

SYSTEM = platform.system()
GUID = re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}')
WINDOWS = {'eco':'a1841308-3541-4fab-bc81-f71556f20b4a', 'normal':'381b4222-f694-41f0-9685-ff5bb260df2e', 'turbo':'8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c'}
LINUX = {'eco':'power-saver','normal':'balanced','turbo':'performance'}

def run(*args):
    # Use system tools only; never execute a command taken from a report or the USB.
    if SYSTEM == 'Windows':
        exe = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32' / (args[0]+'.exe')
    else:
        exe = next((Path(p)/args[0] for p in ('/usr/bin','/bin','/usr/sbin','/sbin') if (Path(p)/args[0]).is_file()), None)
    if not exe or not exe.is_file():
        raise RuntimeError(f'{args[0]} indisponible')
    r = subprocess.run([str(exe), *args[1:]], capture_output=True, text=True, errors='replace', timeout=5, **({'creationflags':subprocess.CREATE_NO_WINDOW} if SYSTEM=='Windows' else {}))
    if r.returncode: raise RuntimeError((r.stderr or r.stdout or 'Commande refusée').strip())
    return r.stdout.strip()

def profiles():
    if SYSTEM == 'Linux':
        out = run('powerprofilesctl','list')
        return {k:v for k,v in LINUX.items() if re.search(r'^\s*\*?\s*'+re.escape(v)+r':',out,re.M)}
    if SYSTEM == 'Windows':
        out = run('powercfg','/list').lower()
        return {k:v for k,v in WINDOWS.items() if v in out}
    return {}

def current():
    if SYSTEM == 'Linux': return run('powerprofilesctl','get')
    if SYSTEM == 'Windows':
        m=GUID.search(run('powercfg','/getactivescheme'))
        if m: return m.group().lower()
        raise RuntimeError('Profil actif introuvable')
    return None

def set_profile(value):
    if SYSTEM == 'Linux' and value in LINUX.values(): run('powerprofilesctl','set',value)
    elif SYSTEM == 'Windows' and GUID.fullmatch(value): run('powercfg','/setactive',value)
    else: raise RuntimeError('Profil incompatible')
    if current() != value: raise RuntimeError('Le profil demandé n’a pas été confirmé')

def snapshot():
    vm=psutil.virtual_memory(); swap=psutil.swap_memory()
    try: freq=psutil.cpu_freq()
    except (OSError, NotImplementedError, AttributeError, psutil.Error, RuntimeError): freq=None
    root=Path.home().anchor or '/'; disk=psutil.disk_usage(root)
    try: battery=psutil.sensors_battery()
    except (OSError, NotImplementedError, AttributeError, psutil.Error, RuntimeError): battery=None
    return {'cpu':psutil.cpu_percent(), 'ram':vm.percent,'swap':swap.percent,'available':vm.available/1024**3,'total':vm.total/1024**3,'freq':freq.current/1000 if freq else None,'disk':disk.free/1024**3,'battery':battery.percent if battery else None,'plugged':battery.power_plugged if battery else None}

def scan():
    rows=[]
    for p in psutil.process_iter(['pid','name','memory_info']):
        try:
            info=p.info; mem=info['memory_info']; rows.append((mem.rss if mem else 0,info['pid'],info['name']))
        except (psutil.Error,OSError): pass
    return '\n'.join(f'{name} (PID {pid}) : {rss/1024**2:.0f} Mio RSS' for rss,pid,name in sorted(rows,key=lambda r:r[0],reverse=True)[:12])

def zram():
    if SYSTEM!='Linux': return 'ZRAM : non applicable à ce système.'
    try: return run('zramctl') or 'ZRAM : aucun périphérique détecté.'
    except (RuntimeError,OSError,subprocess.TimeoutExpired) as e: return f'ZRAM : {e}'

def model():
    if SYSTEM=='Linux':
        try: return ' '.join(Path('/sys/class/dmi/id/'+n).read_text().strip() for n in ('sys_vendor','product_name'))
        except OSError: pass
    if SYSTEM=='Darwin':
        try: return run('sysctl','-n','hw.model')
        except Exception: pass
    return platform.machine()
