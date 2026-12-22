"""A real app nobody here wrote: Windows Calculator, opened in the background. Checked by an independent read."""
from here import LAB, ROOT, SCRATCH
import ctypes,json,re,subprocess,sys,time
sys.path[:0]=[ROOT,LAB]; sys.stdout.reconfigure(encoding='utf-8')
from hands import Hands; from brain import ClaudeBrain, DEFAULT; from pilot import TerpPilot, Window, SYSTEM
u=ctypes.windll.user32
if 'CalculatorApp' in subprocess.run(['tasklist'],capture_output=True,text=True).stdout: sys.exit('Calculator is already open; leaving it alone')
h=Hands('calc'); h.call('set_agent_cursor_enabled',enabled=False); fg=u.GetForegroundWindow()
r=h.call('launch_app',name='Calculator'); print('launch',r['ok'],r['ms'],r['text'][:160].replace('\n',' '))
try:
    for _ in range(40):
        w=[x for x in h.call('list_windows')['data']['windows'] if x.get('title')=='Calculator']
        if w: break
        time.sleep(.2)
    w=w[0]; print(w['app_name'],w['bounds']); time.sleep(1)
    b=ClaudeBrain(DEFAULT,SYSTEM); b.ask('Warm up. Reply with {"do":"look"} only.')
    for goal,check in [("What's forty seven times twelve, plus eight?",r'Display is 572\b'),("Clear that and work out 15 percent of 80.",r'Display is 12\b'),("Switch it to scientific mode.",r'Scientific'),]:
        win=Window(h,w['pid'],w['window_id'])
        r=TerpPilot(h,b,lambda *a:(print('   asked',a),False)[1],lambda k,**f: k=='repair' and print('   repair',f['why'][:200])).run(goal,win)
        t=h.call('get_window_state',pid=w['pid'],window_id=w['window_id'],include_screenshot=False)['data']['tree_markdown']
        print('PASS' if re.search(check,t) and r['status']=='done' else 'FAIL',goal,'|',r['status'],'first',r['first_action_ms'],'total',r['total_ms'],len(r['steps']),'steps',r['calls'],'calls |',r['say'],'| focus kept',u.GetForegroundWindow()==fg)
        if not re.search(check,t): print(t[:1500], json.dumps(r['steps'])[:500])
    b.close()
finally:
    subprocess.run(['taskkill','/IM','CalculatorApp.exe','/F'],capture_output=True); h.close()
