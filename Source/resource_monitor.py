"""Windows resource sampling on a background thread; process values are working sets."""
import ctypes,os,threading
from ctypes import wintypes
from PySide6 import QtCore
from babel_phase2.server import memory_info

class MemoryStatus(ctypes.Structure):
    _fields_=[('length',wintypes.DWORD),('load',wintypes.DWORD),('total_phys',ctypes.c_ulonglong),('avail_phys',ctypes.c_ulonglong),('total_page',ctypes.c_ulonglong),('avail_page',ctypes.c_ulonglong),('total_virtual',ctypes.c_ulonglong),('avail_virtual',ctypes.c_ulonglong),('avail_extended',ctypes.c_ulonglong)]

def _time_value(ft):return (ft.dwHighDateTime<<32)|ft.dwLowDateTime

def _cpu_times():
    idle=wintypes.FILETIME();kernel=wintypes.FILETIME();user=wintypes.FILETIME()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle),ctypes.byref(kernel),ctypes.byref(user)):return None
    return (_time_value(idle),_time_value(kernel),_time_value(user))

def _system_memory():
    status=MemoryStatus();status.length=ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):return None
    return {'used':status.total_phys-status.avail_phys,'total':status.total_phys,'percent':status.load}

class ResourceMonitor(QtCore.QObject):
    updated=QtCore.Signal(object)
    def __init__(self,server,parent=None):
        super().__init__(parent);self.server=server;self._condition=threading.Condition();self._enabled=False;self._shutdown=False;self._interval=3;self._revision=0;self._thread=None
    def set_interval(self,seconds):
        if type(seconds) is not int or seconds not in (1,2,3,4,5):raise ValueError('interval must be 1–5 seconds')
        with self._condition:self._interval=seconds;self._revision+=1;self._condition.notify_all()
    def start(self):
        with self._condition:
            if self._shutdown:return
            self._enabled=True;self._revision+=1
            if self._thread is None:
                self._thread=threading.Thread(target=self._run,daemon=True,name='bpm-resource-monitor');self._thread.start()
            self._condition.notify_all()
    def stop(self):
        with self._condition:self._enabled=False;self._revision+=1;self._condition.notify_all()
    def shutdown(self):
        with self._condition:self._enabled=False;self._shutdown=True;self._condition.notify_all()
    def _run(self):
        previous=None
        while True:
            with self._condition:
                while not self._enabled and not self._shutdown:self._condition.wait();previous=None
                if self._shutdown:return
                revision=self._revision
            try:
                current=_cpu_times();cpu=None
                if previous and current:
                    idle=current[0]-previous[0];total=current[1]+current[2]-previous[1]-previous[2]
                    if total>0:cpu=max(0.0,min(100.0,100*(1-idle/total)))
                previous=current;mem=_system_memory();gui=memory_info(os.getpid());process=self.server.process
                active=bool(process and process.poll() is None);server=memory_info(process.pid) if active else None
                values={'cpu':cpu,'ram':mem,'gui':gui.get('working_set_bytes') if gui else None,'server':server.get('working_set_bytes') if server else None,'active':active}
            except RuntimeError:return
            except (OSError,ValueError,AttributeError):values={'cpu':None,'ram':None,'gui':None,'server':None,'active':False}
            with self._condition:
                if self._shutdown:return
                if self._enabled and revision==self._revision:
                    try:self.updated.emit(values)
                    except RuntimeError:return
                self._condition.wait_for(lambda:self._shutdown or not self._enabled or self._revision!=revision,timeout=self._interval)
