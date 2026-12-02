import sys, time, hashlib, platform, os, tempfile
from pathlib import Path
from collections import deque
from datetime import datetime
import engine as e
import psutil
from PySide6.QtCore import Qt, QTimer, QPointF, QProcess
from PySide6.QtGui import QPainter, QColor, QPen, QPolygonF
from PySide6.QtWidgets import (QApplication,QWidget,QLabel,QProgressBar,QPushButton,QTextEdit,QVBoxLayout,QGridLayout,QMessageBox,QFileDialog,QScrollArea)

class Graph(QWidget):
    def __init__(self):
        super().__init__(); self.values=deque(maxlen=60); self.setMinimumHeight(155)
    def add(self,*values): self.values.append(values); self.update()
    def paintEvent(self,event):
        p=QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing); p.fillRect(self.rect(),QColor('#101923'))
        x,y,w,h=38,24,max(1,self.width()-52),max(1,self.height()-46)
        for n in (0,25,50,75,100):
            yy=y+h*(1-n/100); p.setPen(QColor('#344453')); p.drawLine(QPointF(x,yy),QPointF(x+w,yy)); p.setPen(QColor('#9aafbf')); p.drawText(3,int(yy+4),str(n))
        colors=['#32e5a1','#62adff','#ffbf69']
        for i,c in enumerate(colors):
            p.setPen(QPen(QColor(c),2)); pts=QPolygonF([QPointF(x+w*(60-len(self.values)+j)/59,y+h*(1-v[i]/100)) for j,v in enumerate(self.values)])
            if len(pts)>1:p.drawPolyline(pts)
            elif len(pts):p.drawPoint(pts[0])
            p.drawText(x+i*85,16,['CPU','RAM','SWAP'][i])
        p.setPen(QColor('#9aafbf')); p.drawText(x,int(y+h+16),'−59 s'); p.drawText(int(x+w-30),int(y+h+16),'0 s')

class Booster(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('THEOBOOST X — Universal V3.0'); self.resize(990,790); self.previous=None; self.profiles={}; self.benchmark_job=None; self.scores=[]
        outer=QVBoxLayout(self); scroll=QScrollArea(); scroll.setWidgetResizable(True); outer.addWidget(scroll); content=QWidget(); scroll.setWidget(content); lay=QVBoxLayout(content)
        title=QLabel('THEOBOOST X  /  UNIVERSAL'); title.setStyleSheet('font-size:27px;font-weight:bold;color:#32e5a1'); lay.addWidget(title)
        lay.addWidget(QLabel(f'{platform.system()} {platform.release()} · {platform.machine()} · {e.model()}'))
        self.status=QLabel('Détection…'); self.status.setWordWrap(True); lay.addWidget(self.status)
        self.bars=[]
        for name in ('CPU','RAM','SWAP'):
            bar=QProgressBar(); bar.setRange(0,100); bar.setFormat(name+'  %p%'); lay.addWidget(bar); self.bars.append(bar)
        self.graph=Graph(); lay.addWidget(self.graph)
        self.log=QTextEdit(); self.log.setReadOnly(True); self.log.setMinimumHeight(170)
        grid=QGridLayout(); self.buttons={}
        actions=[('MEGA BOOST',self.boost),('TURBO',lambda:self.mode('turbo')),('NORMAL',lambda:self.mode('normal')),('ECO',lambda:self.mode('eco')),('SCAN RAM',self.scan),('ZRAM',lambda:self.write(e.zram())),('BENCHMARK',self.benchmark),('RESTAURER',self.restore),('RAPPORT',self.save)]
        for i,(name,callback) in enumerate(actions):
            b=QPushButton(name); b.clicked.connect(callback); b.setMinimumHeight(40); grid.addWidget(b,i//3,i%3); self.buttons[name]=b
        lay.addLayout(grid); lay.addWidget(self.log)
        self.setStyleSheet('QWidget{background:#121c27;color:#edf5fa;font-size:14px} QPushButton{background:#203448;border:1px solid #45beae;border-radius:6px;padding:5px} QPushButton:hover{background:#31566b} QPushButton:disabled{color:#71818b;border-color:#43525f} QProgressBar{border:1px solid #425767;text-align:center;min-height:22px;border-radius:4px} QTextEdit{background:#0b141e;font-family:monospace}')
        self.detect(); psutil.cpu_percent(); self.refresh(); self.timer=QTimer(self); self.timer.timeout.connect(self.refresh); self.timer.start(1000)
    def write(self,text): self.log.append(str(text))
    def detect(self):
        try:self.profiles=e.profiles(); self.active=e.current() if self.profiles else None
        except Exception as err:self.profiles={}; self.active=None; self.write(f'Profils indisponibles : {err}')
        for k in ('TURBO','NORMAL','ECO'):self.buttons[k].setEnabled(k.lower() in self.profiles)
        self.buttons['RESTAURER'].setEnabled(self.previous is not None)
        self.buttons['ZRAM'].setEnabled(e.SYSTEM=='Linux')
        self.write('Mode diagnostic disponible. Profils détectés : '+(', '.join(self.profiles) or 'aucun'))
    def refresh(self):
        try:s=e.snapshot()
        except Exception as err:self.status.setText(f'Mesure indisponible : {err}');return
        for bar,key in zip(self.bars,('cpu','ram','swap')):
            v=int(s[key]); bar.setValue(v); color='#ff6577' if v>=85 else '#ffba5c' if v>=65 else '#29ce94'; bar.setStyleSheet('QProgressBar::chunk{background:'+color+';border-radius:3px}')
        self.graph.add(s['cpu'],s['ram'],s['swap']); freq=f"{s['freq']:.2f} GHz" if s['freq'] else 'fréquence N/D'; battery=f" · Batterie {s['battery']:.0f}%" if s['battery'] is not None else ''
        self.status.setText(f"{freq} · RAM libre {s['available']:.2f}/{s['total']:.2f} Gio · Disque libre {s['disk']:.1f} Gio{battery} · Profil : {next((k for k,v in self.profiles.items() if v==self.active),self.active or 'N/D')}")
    def mode(self,key):
        if key not in self.profiles:self.write('Profil indisponible.');return
        if key=='turbo' and QMessageBox.question(self,'Mode TURBO','Privilégier les performances ? Cela peut augmenter la chaleur et la consommation.')!=QMessageBox.StandardButton.Yes:return
        try:
            if self.previous is None:self.previous=e.current()
            e.set_profile(self.profiles[key]); self.active=e.current(); self.write('Profil activé : '+key.upper()); self.buttons['RESTAURER'].setEnabled(True)
        except Exception as err:self.write(f'Profil non confirmé : {err}'); self.buttons['RESTAURER'].setEnabled(self.previous is not None)
    def restore(self):
        if self.previous is None:return True
        try:e.set_profile(self.previous); self.active=e.current(); self.previous=None; self.buttons['RESTAURER'].setEnabled(False); self.write('Profil initial restauré.');return True
        except Exception as err:self.write(f'Restauration impossible : {err}');return False
    def scan(self):
        self.write('=== Processus : mémoire RSS (partage possible) ==='); self.write(e.scan())
    def boost(self):
        self.write('=== MEGA BOOST ===')
        if 'turbo' in self.profiles:self.mode('turbo')
        else:self.write('Aucun profil TURBO disponible : diagnostic uniquement.')
        self.write(e.zram()); self.scan(); self.write('Ferme manuellement les applications inutiles après avoir sauvegardé ton travail.')
    def benchmark(self):
        if self.benchmark_job:return
        self.write('Test SHA256 en cours…'); self.buttons['BENCHMARK'].setEnabled(False)
        self.benchmark_job=QProcess(self); self.benchmark_job.finished.connect(self.benchmark_done); self.benchmark_job.errorOccurred.connect(self.benchmark_error)
        fd, self.benchmark_file=tempfile.mkstemp(prefix='theoboost-',suffix='.txt'); os.close(fd)
        args=['--benchmark-worker',self.benchmark_file] if getattr(sys,'frozen',False) else [str(Path(__file__).resolve()),'--benchmark-worker',self.benchmark_file]; self.benchmark_job.start(sys.executable,args)
    def benchmark_error(self,err):
        if self.benchmark_job and self.benchmark_job.state()==QProcess.ProcessState.NotRunning:self.write('Impossible de démarrer le test.'); Path(self.benchmark_file).unlink(missing_ok=True); self.benchmark_job.deleteLater(); self.benchmark_job=None; self.buttons['BENCHMARK'].setEnabled(True)
    def benchmark_done(self,code,status):
        if not self.benchmark_job:return
        try:out=Path(self.benchmark_file).read_text().strip()
        except OSError:out=''
        Path(self.benchmark_file).unlink(missing_ok=True)
        try:
            if code!=0:raise ValueError()
            score=float(out); self.scores.append(score); self.write(f'SHA256 : {score:.1f} Mio/s ({self.active or "profil inconnu"})')
            if len(self.scores)>1 and self.scores[0]>0:self.write(f'Écart avec le premier test : {(score/self.scores[0]-1)*100:+.1f}%')
        except ValueError:self.write('Test non concluant : '+out)
        self.benchmark_job.deleteLater(); self.benchmark_job=None; self.buttons['BENCHMARK'].setEnabled(True)
    def save(self):
        base=Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
        name,_=QFileDialog.getSaveFileName(self,'Enregistrer le rapport',str(base/('rapport-'+datetime.now().strftime('%Y%m%d-%H%M%S')+'.txt')),'Texte (*.txt)')
        if name:
            try:Path(name).write_text(self.status.text()+'\n'+self.log.toPlainText(),encoding='utf-8');self.write('Rapport enregistré.')
            except OSError as err:self.write(str(err))
    def closeEvent(self,event):
        if self.previous is not None and not self.restore():
            if QMessageBox.question(self,'Profil non restauré','Fermer malgré tout ?')!=QMessageBox.StandardButton.Yes:event.ignore();return
        if self.benchmark_job:self.benchmark_job.kill(); self.benchmark_job.waitForFinished(1000)
        event.accept()

if __name__=='__main__':
    if '--benchmark-worker' in sys.argv:
        data=b'x'*1048576; start=time.perf_counter()
        for _ in range(512):hashlib.sha256(data).digest()
        Path(sys.argv[sys.argv.index('--benchmark-worker')+1]).write_text(str(512/max(time.perf_counter()-start,1e-9))); sys.exit(0)
    app=QApplication(sys.argv); win=Booster(); win.show(); sys.exit(app.exec())
