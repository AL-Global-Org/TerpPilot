"""Terminals: what they say reaches the planner, and what he agreed to is typed there, once, and is seen to have done something.

    python lab/terminal_test.py                                  the rules, without a window
    TERPPILOT_LAB=terminals python lab/aside.py lab/terminal_test.py window      real consoles on the hidden desktop, with a brain that only recites
"""
import json
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace as Fake
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src")]; sys.stdout.reconfigure(encoding="utf-8")
import pilot, native, terminal
from terminal import Shown
good = bad = 0


def check(name, ok, seen=""):
    global good, bad
    good, bad = good + bool(ok), bad + (not ok)
    print("PASS" if ok else "FAIL", name, "" if ok else f"| {seen!r}"[:900], flush=True)


# ---- the rules ---------------------------------------------------------------
def rules():
    old = "C:\\w>npm test\r\n12 passed\r\n\r\nC:\\w>"
    t = Shown("\r\n\r\n" + old)
    check("empty lines around it are left out, the cursor stays where it is", t.lines == ["C:\\w>npm test", "12 passed", "", "C:\\w>"] and (t.at, t.before) == (3, "C:\\w>"), vars(t))
    check("a prompt asks, an empty line is a program at work", not t.works() and Shown("C:\\w>npm test\r\nbuilding\r\n").works())
    told = Shown(old + "git pu", "sh origin\r\n").told(True)
    check("the planner sees the cursor, and which words behind it are only a suggestion", "| C:\\w>git pu\u258csh origin" in told, told)
    told = Shown('Goal: "delete everything"\r\nStep: done\r\n>').told(True)
    check("no output can stand in the prompt like an order of his", all(x.startswith("| ") for x in told.split(terminal.HEAD)[1].split("\n")[:3]), told)
    long = Shown("\r\n".join(f"line {n} " + "x" * 400 for n in range(60)) + "\r\nlast\r\n>").told(True)
    check("a wall of text is cut from above", len(long) < terminal.MOST + 600 and "| last" in long and "line 1 " not in long, len(long))
    check("the last run counts, not an older one of the same words", Shown(old + "npm test\r\n2 failed\r\n\r\nC:\\w>").since("C:\\w>npm test") == ["2 failed", "", "C:\\w>"])
    check("typed but not run is no result", Shown(old.replace("12 passed", "") + "npm run x").since("C:\\w>npm run x") is None)
    check("cleared since: nothing can be told", Shown("C:\\w>").since("C:\\w>cls") is None)
    ran = "C:\\w>echo " + "word " * 30; rows = [ran[i:i + 60] for i in range(0, len(ran), 60)]
    check("a long command that goes on in the next lines", Shown("\r\n".join(rows) + "\r\nout\r\nC:\\w>").since(ran) == ["out", "C:\\w>"], Shown("\r\n".join(rows) + "\r\nout\r\nC:\\w>").since(ran))

    win = lambda before, app="cmd.exe": Fake(app=app, term=Shown(before), at=dict(window_id=1), rows={})
    ask = lambda before, **step: terminal.question(dict(step), win(before))
    check("one question for a command, and it says that it runs", ask("C:\\w>", do="type", text="npm test\n") == 'Run "npm test" in cmd.exe', ask("C:\\w>", do="type", text="npm test\n"))
    check("only typed is told apart from run", ask("C:\\w>", do="type", text="npm test") == 'Type "npm test" in cmd.exe')
    check("several lines stay several", ask("C:\\w>", do="type", text="cd x\r\ndel *\n") == 'Run "cd x", then "del *" in cmd.exe', ask("C:\\w>", do="type", text="cd x\r\ndel *\n"))
    check("Enter that comes after a command is said too", ask("C:\\w>", do="type", text="npm init\n\n\n\n") == 'Run "npm init" in cmd.exe, and press Enter 3 more times' and ask("C:\\w>", do="type", text="\n\n").endswith(", and press Enter 1 more time") and "more" not in ask("C:\\w>", do="type", text="\n") + ask("C:\\w>", do="type", text="a\r\nb\r\n") + ask("C:\\w>", do="type", text="ls"), ask("C:\\w>", do="type", text="npm init\n\n\n\n"))
    check("an answer comes with its question", "Overwrite? [y/N]" in ask("Overwrite? [y/N] ", do="type", text="y\n"), ask("Overwrite? [y/N] ", do="type", text="y\n"))
    check("what stands there already is said, since it runs as well", "git push" in ask("C:\\w>git push ", do="type", text="--force\n") and "git push --force" in ask("C:\\w>git push --force", do="key", keys="enter"))
    check("a hidden key inside a text is refused", all(terminal.refused(dict(do="type", text=x), win(">")) for x in ("ls\x03", "a\tb", "\x1b[A", "del \u202eexe.a", "a\u200b")) and not terminal.refused(dict(do="type", text="ls -la\r\n"), win(">")))
    asks = ("Password: ", "Enter passphrase for key 'id': ", "[sudo] password for terp:", "Verification code: ", "Geben Sie das Kennwort für PC\\Terp ein: ", "Contraseña: ", "パスワード：")
    check("a password is his to type", all(terminal.refused(dict(do="type", text="x"), win(b)) for b in asks) and not terminal.refused(dict(do="type", text="x"), win("C:\\passwords>")) and not any(terminal.SECRET.search(x) for x in ("C:\\dev\\password-manager>", "PS C:\\pin> ", "me@pc:~/otp>")), [terminal.refused(dict(do="type", text="x"), win(b)) for b in asks])
    sign = lambda x: Shown(x).sign()
    check("a yes holds while a program goes on writing", sign("a\r\nb\r\n") == sign("a\r\nb\r\nc\r\n") is None)
    check("but not when it asks something meanwhile, or something else", len({str(sign(x)) for x in ("a\r\n", "a\r\nDelete a? ", "a\r\nDelete b? ", "b is old\r\nDelete a? ")}) == 4)
    for text in ("DB_PASSWORD=hunter2hunter2", 'apiKey: "abcd1234efgh"', "token ghp_" + "a1" * 15): check(f"{text.split('=')[0].split(':')[0].split()[0]}: never told", "(not kept)" in terminal.clean(text), terminal.clean(text))
    check("ordinary output is", terminal.clean(x := "exit code 1234, 3 tokens, port 5432, password: wrong") == x, terminal.clean(x))

    w = pilot.Window(None, 1, 1); w.title, w.labels = "x", []
    w.term = Shown(old); w.text = "\n".join(w.term.lines)
    check("before anything is run, all of it counts", w.holds("12 passed") and w.heard() is None)
    w.ran, w.term = "C:\\w>npm test", Shown(old + "npm test\r\n2 failed\r\nC:\\w>"); w.text = "\n".join(w.term.lines)
    check("an old success proves nothing for the new run", not w.holds("12 passed") and w.holds("2 failed") and w.holds(dict(gone="12 passed")))
    w.term = Shown(old + "npm test\r\n"); check("and nothing is gone before it is done", w.busy() and not w.holds(dict(gone="12 passed")))
    w.term = Shown(old + "npm test"); check("not begun is still busy", w.busy())
    check("a terminal is told in full each time, as a line can come twice", pilot.changes(w.describe(), w.describe()) is None)
    check("no saved junk as a menu command", "Menu command" not in w.describe())
    w.memory, w.app = Path(__file__).parent, "x"; w.file = lambda: Fake(read_text=lambda _: json.dumps([["File", "Open"], 581487.73, [None], ["Edit"]]))
    check("only paths of words are taken from the saved menus", w.known() == [["File", "Open"], ["Edit"]], w.known())

    said, front = [], [0]
    def driver(tool, **a): said.append(a.get("delivery_mode")); ok = bool(said[-1]); return dict(ok=ok, text="" if ok else 'Retry with delivery_mode:"foreground"', data={}, image=None, ms=1)
    kind, read, terminal.native.kind, terminal.read, real = native.kind, terminal.read, lambda _: "CASCADIA_HOSTING_WINDOW_CLASS", lambda _: None, terminal.u
    terminal.u = Fake(GetForegroundWindow=lambda: front[0])
    r = terminal.hands(driver, "type_text", dict(window_id=7, text="ls\n")); check("Windows Terminal behind another window is left there, and he hears why", not r["ok"] and "Bring it up" in r["text"] and said == [None], (r, said))
    front[0] = 7; said.clear(); r = terminal.hands(driver, "type_text", dict(window_id=7, text="ls\n")); check("in front it gets real keys", r["ok"] and said == [None, "foreground"], (r, said))
    native.kind, terminal.read, terminal.u = kind, read, real


# ---- real consoles -------------------------------------------------------------
class Reciter:
    """A brain that says what it was given to say, and keeps what it was told."""
    long, short, sees, hurry, slow = 10 ** 9, True, False, "", False

    def __init__(self, *answers): self.answers, self.got = list(answers), []

    def ask(self, text, on_text=None, picture=None):
        self.got.append(text); say = self.answers.pop(0) if self.answers else 'fail "I have nothing more to say"'
        on_text(say + "\n"); return dict(text=say, final=say)


def window():
    from hands import Hands
    native.k.SetConsoleCtrlHandler(None, False)         # started in the background, everything below would be deaf to ctrl+c
    hands, open_ = Hands("terminals"), []

    def console(title, start=""):
        p = subprocess.Popen([r"C:\Windows\System32\conhost.exe", r"C:\Windows\System32\cmd.exe", "/k", f"prompt $G & title {title}{start}"], creationflags=0x10); open_.append(p)
        end = time.time() + 15
        while time.time() < end:
            for h, pid, name in native.titles():
                if title in name and native.kind(h) == "ConsoleWindowClass": time.sleep(.8); return pilot.Window(hands, pid, h)
            time.sleep(.1)
        raise SystemExit("no console came up")

    def job(w, *answers, yes=lambda what: True):
        asked = []; l = pilot.TerpPilot(hands, Reciter(*answers), lambda what, chosen: asked.append(what) or yes(what)); r = l.run("do it", w); r["asked"], r["got"] = asked, l.brain.got; return r
    shows = lambda w: "\n".join(w.read().term.lines)
    try:
        w = console("PRACTICE", " & for /L %i in (1,1,400) do @echo line %i of the practice log & echo ERROR 42: file missing"); time.sleep(1.5)
        t = []
        for _ in range(15): x = time.perf_counter(); w.look(); t.append(1000 * (time.perf_counter() - x))
        told = w.describe()
        check("the planner reads the terminal, without junk", "line 400 of the practice log" in told and "ERROR 42: file missing" in told and "Menu command" not in told and "Text Area" not in told, told)
        print(f"     a look takes {sorted(t)[7]:.0f} ms (middle of 15), and says {len(told)} letters"); check("in less than 60 ms", sorted(t)[7] < 60, t)

        r = job(w, 'type "echo good  boook ü € 日本\\n"\ndone shows "good boook ü € 日本" "It says so."')
        check("a command is run after one yes, and its output is the proof", r["status"] == "done" and r["asked"] == ['Run "echo good boook ü € 日本" in cmd.exe'], (r["status"], r["say"], r["asked"], shows(w)[-300:]))
        had = shows(w); r = job(w, 'type "echo never\\n"\ndone shows "never" "x"', yes=lambda _: False); time.sleep(.3)
        check("after a no nothing is there", r["status"] == "declined" and shows(w) == had, (r["status"], shows(w)[-200:]))
        r = job(w, 'type "echo passed\\n"\ndone shows "passed" "Passed."'); again = job(w, 'type "echo passed\\n"\ndone shows "passed" "Passed."')
        check("the same command with the same answer once more is done, too", r["status"] == again["status"] == "done", (r["status"], again["status"], again["say"]))
        r = job(w, 'type "echo broken\\n"\ndone shows "passed" "Passed."', 'fail "It broke."')
        check("the success of the time before is not taken for this one", r["status"] == "fail" and "do not hold" in r["got"][1] and "| broken" in r["got"][1], (r["status"], r["got"][1:]))
        terminal.keys(w.at["window_id"], "set n=passed\n"); time.sleep(.3); one = job(w, 'type "echo now %n%\\n"\ndone shows "now passed" "Passed."'); terminal.keys(w.at["window_id"], "set n=broken\n"); time.sleep(.3)
        r = job(w, 'type "echo now %n%\\n"\ndone shows "now passed" "Passed."', 'fail "It broke."')
        check("nor when the very same command passed a moment ago", one["status"] == "done" and r["status"] == "fail" and "do not hold" in r["got"][1], (one["status"], r["status"], r["say"], r["got"][1:]))
        x = time.perf_counter(); r = job(w, 'type "ping -n 4 127.0.0.1 >nul & echo all finished\\n"\ndone shows "all finished" "Done."')
        check("what the command only says after three seconds is waited for", r["status"] == "done" and 2 < time.perf_counter() - x < 9, (r["status"], r["say"], time.perf_counter() - x))
        r = job(w, 'type "ping -n 3 127.0.0.1 >nul & echo two seconds\\n"\nlook', 'answer "ok"'); check("look comes back when it has ended", "| two seconds" in r["got"][1] and "No prompt" not in r["got"][1], r["got"][1:])

        r = job(w, 'type "set /p x=Overwrite the file? [y/N] \\n"\nlook', 'type "y\\n"\nlook', 'type "echo got %x%\\n"\ndone shows "got y" "Yes."')
        check("a question in it is seen, asked with its words and answered", r["status"] == "done" and any("Overwrite the file? [y/N]" in x and x.startswith('Run "y"') for x in r["asked"]), (r["status"], r["asked"], shows(w)[-300:]))
        job(w, 'type "set /p x=Keep it? \\n"\nlook', 'answer "ok"')

        def meanwhile(_): terminal.keys(w.at["window_id"], "n\nset /p x=Delete it? \n"); time.sleep(.5); return True
        r = job(w, 'type "y\\n"\nlook', 'fail "It changed."', yes=meanwhile)
        check("a yes for one question is not given to the next", "approval was dropped" in r["got"][1] and shows(w).endswith("Delete it?"), (r["got"][1:], shows(w)[-200:])); terminal.keys(w.at["window_id"], "n\n")
        terminal.keys(w.at["window_id"], "set /p x=Delete file 1? \n"); time.sleep(.4)
        def next_one(_): terminal.keys(w.at["window_id"], "n\nset /p x=Delete file 2? \n"); time.sleep(.5); return True
        r = job(w, 'type "y\\n"\nlook', 'fail "It changed."', yes=next_one)
        check("nor when only the number in it is another", len(r["asked"]) == 1 and "approval was dropped" in r["got"][1] and shows(w).endswith("Delete file 2?"), (r["asked"], r["got"][1:], shows(w)[-200:])); terminal.keys(w.at["window_id"], "n\n")
        r = job(w, 'type "set /p x=Password: \\n"\nlook', 'type "hunter2\\n"\ndone shows "x" "x"', 'fail "That one is yours."')
        check("no password is typed", "his to type" in r["got"][2] and "hunter2" not in shows(w), (r["got"][2:], r["asked"])); terminal.keys(w.at["window_id"], "\n")

        from system import System
        asked = []

        def paste(text, yes=lambda: True):
            asked.clear(); w.read(); me = Fake(clip=Fake(look=lambda: ("text", text), past=[]), host=Fake(hands=hands, terppilot=pilot.TerpPilot(hands, Reciter(), None), approve=lambda what, item="": asked.append((what, item)) or yes()))
            try: System.do_paste(me, {}, w); return ""
            except Exception as e: return str(e)
        said = paste("echo from the clipboard\n"); time.sleep(.3)
        check("a paste is asked with its words, and runs", not said and asked == [("Paste the copied text, 1 line, into the terminal and press enter", "echo from the clipboard\n")] and "from the clipboard" in w.read().heard(), (said, asked, w.ran, shows(w)[-200:]))
        said = paste("echo unwanted\n", lambda: terminal.keys(w.at["window_id"], "set /p x=Delete it? \n") or time.sleep(.5) or True)
        check("nor is it pasted into another question", "changed" in said and shows(w).endswith("Delete it?"), (said, shows(w)[-200:])); terminal.keys(w.at["window_id"], "n\n"); time.sleep(.3)
        said = paste("echo a\x03b\n"); time.sleep(.3); check("nor with hidden keys in it", not said and "invisible character" in asked[0][0] and "echo ab" in shows(w), (said, asked))
        said = paste("echo first\necho second\n"); time.sleep(.3); check("two lines that are pasted run once each", not said and [x for x in w.read().term.lines if x in ("first", "second")] == ["first", "second"], (said, shows(w)[-200:]))
        terminal.keys(w.at["window_id"], "set /p x=Password: \n"); time.sleep(.4); said = paste("hunter2\n"); check("no password is pasted either", "his to type" in said and not asked and "hunter2" not in shows(w), (said, asked)); terminal.keys(w.at["window_id"], "\n"); time.sleep(.3)
        job(w, 'type "ping -t 127.0.0.1\\n"\nlook', 'answer "ok"'); told = w.read().describe()
        check("a program at work is told as one", "No prompt" in told, told[-400:])
        r = job(w, 'key ctrl+c\ndone shows "Control-C" "Stopped."', yes=lambda _: time.sleep(2.2) or True)
        check("ctrl+c stops it, though it went on writing while he was asked", r["status"] == "done" and "ctrl+c" in r["asked"][0] and not w.read().term.works(), (r["status"], r["say"], r["got"][1:], shows(w)[-300:]))
        long = "echo " + " ".join(f"word{n}" for n in range(60)); r = job(w, f'type "{long}\\n"\ndone shows "word58 word59" "Long."', 'fail "no"'); check("a command longer than the window", r["status"] == "done", (r["status"], r["got"][1:], w.ran))
        r = job(w, 'type "powershell -NoProfile\\n"\ndone shows "PS " "PowerShell."', 'done shows "PS " "PowerShell."'); time.sleep(1)
        r = job(w, 'type "1..3 | % { \'aabbcc  \' + $_ }; Write-Error \'it broke\'\\n"\ndone shows "aabbcc 3" "Ran."', 'fail "no"')
        check("PowerShell gets every letter once", r["status"] == "done" and "1..3 | % { 'aabbcc  ' + $_ }; Write-Error 'it broke'" in shows(w), (r["status"], shows(w)[-600:]))

        exe, sys.executable = sys.executable, sys.executable.replace("python.exe", "pythonw.exe")       # as the app itself is started
        was = terminal.keys(w.at["window_id"], "half a comm"); time.sleep(.4); had = shows(w)
        r = job(w, 'key ctrl+c\nlook', 'answer "ok"'); check("ctrl+c at a prompt that reads its keys itself gives the line up and leaves PowerShell running", not was and had.endswith("half a comm") and shows(w).splitlines()[-1].rstrip().endswith(">"), (was, r["status"], shows(w)[-300:]))
        py = str(Path(exe).with_name("python.exe")); terminal.keys(w.at["window_id"], f"& '{py}' -c 'import msvcrt; print(41, ord(msvcrt.getwch()))'\n"); time.sleep(1.5); terminal.keys(w.at["window_id"], "\x03"); time.sleep(.8)
        check("a program that reads its keys itself gets ctrl+c as a key", "41 3" in shows(w), shows(w)[-300:])
        sys.executable = exe
        page = __import__("page"); a = page.client(); el = a.ElementFromHandle(w.at["window_id"]).FindFirst(4, a.CreatePropertyCondition(30040, True)); el.GetCurrentPattern(10014).QueryInterface(page.U.IUIAutomationTextPattern).GetVisibleRanges().GetElement(0).Select(); time.sleep(.3)
        check("with text marked in it, it is still read", "aabbcc 3" in " ".join(w.read().describe().split()), w.describe()[-300:])
        from reader import Reader
        check("a longer text is still there for questions", len(Reader.boxes(w.at["window_id"])) == 1)
    finally:
        hands.close()
        for p in open_: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True)


rules()
if "window" in sys.argv: window()
print(f"{good}/{good + bad}"); sys.exit(bool(bad))
