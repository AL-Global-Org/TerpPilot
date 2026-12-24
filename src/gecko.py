"""Firefox and the browsers made from it: Zen, LibreWolf, Waterfox, Floorp.

They draw their own window and describe it to Windows themselves since Firefox 143, in another way than Chrome does. What is used here stands in Mozilla's source
(accessible/windows/uia/uiaRawElmProvider.cpp, accessible/xul/XULTabAccessible.cpp, browser/base/content/navigator-toolbox.inc.xhtml, widget/windows/nsWindow.cpp
and WinMouseScrollHandler.cpp in github.com/mozilla-firefox/firefox, read on 23 December 2026):
- every part tells the id it has in Firefox's own page, so the row of tabs and the stack of pages are found by name, in any language
- pages of tabs behind are all there, and say that they are off screen
- a turn of the wheel goes to the window under his real pointer, wherever it was sent. But every part can be asked to come into view
- it says where the cursor is only while its window is the active one
An older Firefox, or one that does not describe itself like this, is worked as any other program, through the driver. lab/gecko_test.py has the stand-in.
"""
import contextlib
import re
import time

import native
import pc
import privacy
import reflex

KIND, FRAME, ID, OFF = "MozillaWindowClass", 30024, 30011, 30022
QUESTION = "chrome://global/content/commonDialog"       # "Leave this page?" and what a page asks with confirm()
PATIENCE = 1.5                                          # seconds one that has just started gets to say it
known = {}                                              # (window, process) -> does it describe itself; until when that is believed


def ours(hwnd):
    """Is this a window of Firefox that can be worked like a page?"""
    if native.kind(hwnd) != KIND:
        return False
    from page import client, comtypes, u, c, w          # here, because page.py needs this file
    pid = w.DWORD()
    u.GetWindowThreadProcessId(w.HWND(hwnd), c.byref(pid))
    says, until = known.get((hwnd, pid.value), (None, 0))
    if time.monotonic() > until:
        end, says = time.monotonic() + PATIENCE * (says is None), False        # the first question wakes the part of it that answers, and that takes a moment
        fox = privacy.program(pid.value).casefold() in reflex.FOXES            # Thunderbird has windows of this kind, too
        while fox and not says:
            try:
                says = client().ElementFromHandle(hwnd).GetCurrentPropertyValue(FRAME) == "Gecko"
            except comtypes.COMError:
                pass
            if says or time.monotonic() >= end:
                break
            time.sleep(.05)
        known[hwnd, pid.value] = says, time.monotonic() + (3600 if says else 2)
    return says


def called(a, root, id):
    return root.FindFirst(4, a.CreatePropertyCondition(ID, id))


def pages(a, root):
    """The pages that can be seen, one or two side by side, and the questions that lie over them. Looks into no tab that is behind."""
    seen, out, asks = a.CreatePropertyCondition(OFF, False), [], []
    all_ = lambda el, how, rule: (lambda f: [f.GetElement(i) for i in range(min(f.Length, 60))])(el.FindAll(how, rule))
    deck, shown = called(a, root, "tabbrowser-tabpanels"), a.CreateAndCondition(a.document, seen)
    for part in all_(deck, 2, seen) if deck else [root]:
        docs = all_(part, 4, shown)
        asks += [d for d in docs if address(d).startswith(QUESTION)]
        out += [d for d in docs if not address(d).startswith("chrome://")][:None if part is root else 1]          # behind the first one come the frames in it
    return out, asks


def address(doc):
    return doc.GetCurrentPropertyValue(30045) or ""


def bar(a, root):
    """The address field."""
    box = called(a, root, "urlbar-input")
    return box or (up := called(a, root, "urlbar")) and up.FindFirst(4, a.edit)


@contextlib.contextmanager
def raised(host, window, asked=True):
    """Around an address in a tab of its own: Firefox takes one only while it is in front. So its window comes up for that long, and then the one he had comes back, unless he went somewhere else himself.
    Not over a game, not where others see his screen, and not for something he did not ask for (asked). Then that is said before a tab is opened."""
    hwnd, his, desk = window.at["window_id"], native.u.GetForegroundWindow(), host.desktop
    if not getattr(window, "fox", False) or his == hwnd:
        yield
        return
    import gaming, habits, undo, veil                   # here, because page.py needs this file
    from pilot import Stop
    no = pc.Trouble("Firefox takes an address only while it is in front. Go to Firefox for a moment, then ask me again")
    was, find = desk.front, lambda h: next((x for x in desk.windows() if x["window_id"] == h), None)
    if not asked or gaming.games.at(his) or veil.why(host) or not (x := find(hwnd)):
        raise no
    undo.until(lambda: not habits.by_hand(his, 400), 2)             # what he types at this moment would go into Firefox
    try:
        with contextlib.suppress(Stop):
            desk.front_of(x)
        if not undo.until(lambda: native.u.GetForegroundWindow() == hwnd, 1):
            raise no
        yield
    finally:
        if native.u.GetForegroundWindow() in (hwnd, his) and (x := find(his) or was != hwnd and find(was)):
            with contextlib.suppress(Stop):
                desk.front_of(x)
            desk.front = was                    # "this window" is still the one he worked in


def turn(a, page, where, row=None):
    """Scroll by asking a part further on to come into view. Not one that lies in a list with a scroll bar of its own: then only that list would move.
    With a row it is the list around that row, the smallest box that has more in it than it shows."""
    from page import U, box_of
    up, walk = where in ("up", "top"), a.RawViewWalker

    def beyond(box, el):
        """What lies further up or down in it, the nearest first."""
        found = el.FindAllBuildCache(4, a.CreateTrueCondition(), a.glimpse)
        rows = [(e, e.CachedBoundingRectangle) for e in (found.GetElement(i) for i in range(found.Length))]
        far = [(box[1] - b.top if up else b.bottom - box[3], e) for e, b in rows if b.right > box[0] and b.left < box[2] and 0 < b.bottom - b.top < box[3] - box[1]]
        return sorted((x for x in far if x[0] > 2), key=lambda x: x[0])

    def loose(e, box):
        """Is there no smaller box between it and the part that is to scroll, which it lies outside of?"""
        b, deep = box_of(e), 0
        while (e := walk.GetParentElement(e)) and (o := box_of(e)) != box and (deep := deep + 1) < 60:
            if o[3] > o[1] and (b[3] <= o[1] or b[1] >= o[3]):
                return False
        return True
    part, box = page.doc, box_of(page.doc)
    if row:
        el, last = row["el"], None
        while (el := walk.GetParentElement(el)) and el.CurrentControlType != 50030:
            if (now := box_of(el)) != last and beyond(now, el):
                part, box = el, now
                break
            last = now
    rows = beyond(box, part)
    if where in ("up", "down"):                 # most of one screen: the last one that is no further than that comes first
        near = [x for x in rows if x[0] <= .85 * (box[3] - box[1])]
        rows = near[::-1] + rows[len(near):]
    else:
        rows = rows[::-1]
    for _, e in rows[:40]:
        if loose(e, box):
            e.GetCurrentPattern(10017).QueryInterface(U.IUIAutomationScrollItemPattern).ScrollIntoView()
            return True
    return False


def chosen(page, r, want, wait=1.2):
    """Does the drop-down say so by now?"""
    end = time.perf_counter() + wait
    while time.perf_counter() < end:
        if re.sub(r"\s+", " ", page.value_of(r)).strip().casefold() == " ".join(want.split()).casefold():
            return True
        time.sleep(.03)
    return False
