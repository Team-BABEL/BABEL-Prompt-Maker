from fixture7 import *
def run(t,actions):
 p,h=launch(t/'BPM.exe')
 print(p.pid,label(h),flush=True)
 try:
    assert '2.0.0' in label(h)
    for a in actions:
        if a.startswith('s:'):shot(h,t.name+a[2:])
        elif a.startswith('w:'):time.sleep(float(a[2:]))
        elif a.startswith('k:'):
            for ch in a[2:].split(','):
                k=int(ch);u.PostMessageW(h,256,k,1);u.PostMessageW(h,257,k,1);time.sleep(.18)
        elif a=='down':
            top=next((j for j in find(p.pid) if j!=h),h)
            for k in [40,13]:
                u.PostMessageW(top,256,k,1);u.PostMessageW(top,257,k,1);time.sleep(.25)
        elif a=='text':
            for ch in 'A single green pear on a white table. No people.':u.PostMessageW(h,258,ord(ch),1)
        elif a=='server':
            cmd=f"Get-CimInstance Win32_Process -Filter \"ParentProcessId={p.pid} AND Name='llama-server.exe'\" | Select-Object -ExpandProperty CommandLine"
            line=subprocess.check_output(['powershell.exe','-NoProfile','-Command',cmd],creationflags=subprocess.CREATE_NO_WINDOW).decode(errors='replace')
            print(line,flush=True)
            with (Q/(t.name+'.txt')).open('a') as f:f.write(line+'\n')
        else:click(h,*map(int,a.split(',')))
 finally:
    u.PostMessageW(h,16,0,0);p.wait(15)
if __name__=='__main__':run({'c':N,'u':U}[sys.argv[1]],sys.argv[2:])
