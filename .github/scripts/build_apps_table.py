#!/usr/bin/env python3
"""Build the "Applications" table of bsd/index.html from the inventory in pearOS-bsd/docs.

    python3 .github/scripts/build_apps_table.py [DEFAULT-APPS.md] [PICS_DIR]

Reads the inventory table (development/DEFAULT-APPS.md), turns the screenshots of our apps
(~/.pear/pics/apps/*.png, the cropped ones) into webp files under assets/images/bsd/apps/, and
rewrites the block between <!--apps:begin--> and <!--apps:end--> in bsd/index.html (inserted
before the "New on 16 December" block the first time).  No Apple file or Apple picture is used.
Run it again after the inventory or the pictures change.
"""
import html
import os
import re
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PAGE = os.path.join(ROOT, "bsd", "index.html")
OUT = os.path.join(ROOT, "assets", "images", "bsd", "apps")
DOC = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/pearOS/docs/development/DEFAULT-APPS.md")
PICS = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser("~/.pear/pics/apps")

# where the application lives in macOS 26 (column "where" of the inventory)
PATHS = {
    "Applications": "/System/Applications/",
    "Applications/Utilities": "/System/Applications/Utilities/",
    "CoreServices": "/System/Library/CoreServices/",
    "CoreServices/Applications": "/System/Library/CoreServices/Applications/",
    "Finder.app": "/System/Library/CoreServices/Finder.app/Contents/Applications/",
    "Applications (cryptex)": "/System/Cryptexes/App/System/Applications/",
}

# applications that run on pearOS itself in the current image (real pearOS pictures already on the page)
ON_PEAROS = {
    "Finder": "column-light",
    "Dock": "desktop-light",
    "Spotlight": "spotlight-light",
    "Preview": "quickpic-light",
    "SystemUIServer": "desktop-light",
    "loginwindow": None,
    "ControlCenter": "cctiles-light",
    "NotificationCenter": "desktop-light",
    "WindowManager": "desktop-light",
    # our Mach-O applications run on pearOS (pictures taken on the ISO VM, ~/.pear/pics/apps/<key>.png; docs/development/APPS-ON-PEAROS.md)
    "Audio MIDI Setup": "audiomidisetup-pearos",
    "Books": "books-pearos",
    "Calculator": "calculator-pearos",
    "Calendar": "calendar-pearos",
    "Digital Color Meter": "digitalcolormeter-pearos",
    "Disk Utility": "diskutility-pearos",
    "Grapher": "grapher-pearos",
    "Home": "home-pearos",
    "Image Capture": "imagecapture-pearos",
    "Keychain Access": "keychainaccess-pearos",
    "KeyboardSetupAssistant": "keyboardsetupassistant-pearos",
    "System Settings": "systemsettings-pearos",
    "Music": "music-pearos",
    "Notes": "notes-pearos",
    "Terminal": "terminal-pearos",
    "Paired Devices": "paireddevices-pearos",
    "AppleScript Utility": "pearscriptutility-pearos",
    "Podcasts": "podcasts-pearos",
    "Stickies": "stickies-pearos",
    "System Information": "systeminformation-pearos",
    "TV": "tv-pearos",
    "Ticket Viewer": "ticketviewer-pearos",
    "Tips": "tips-pearos",
    "Weather": "weather-pearos",
    "Console": "console-pearos",
    "Activity Monitor": "activitymonitor-pearos",
    "Script Editor": "scripteditor-pearos",
    "TextEdit": "textedit-pearos",
    "Reminders": "reminders-pearos",
    "Stocks": "stocks-pearos",
    "Maps": "maps-pearos",
    "News": "news-pearos",
    "Photo Booth": "photobooth-pearos",
    "VoiceMemos": "voicememos-pearos",
    # 2026-12-18: re-run of apps main on ISO 37 (dv17): the window opens, pictures ~/.pear/pics/apps/<key>.png (APPS-ON-PEAROS.md)
    "AirPort Utility": "airportutility-pearos",
    "App Store": "appstore-pearos",
    "Boot Camp Assistant": "bootcampassistant-pearos",
    "Calibration Assistant": "calibrationassistant-pearos",
    "Clock": "clock-pearos",
    "ColorSync Utility": "colorsyncutility-pearos",
    "Contacts": "contacts-pearos",
    "Display Calibrator": "displaycalibrator-pearos",
    "Freeform": "freeform-pearos",
    "Messages": "messages-pearos",
    "Migration Assistant": "migrationassistant-pearos",
    "Passwords": "passwords-pearos",
    "Phone": "phone-pearos",
    "Photos": "photos-pearos",
    # 2026-12-18 (cache5 night): the window shows on the ISO VM (cache disk with AppKit's nibs and more fonts; darwinator that takes more than 64 ports in a message; glyphs with the missing names)
    "Dictionary": "dictionary-pearos",
    "Font Book": "fontbook-pearos",
    "FindMy": "findit-pearos",
    "Games": "pames-pearos",
    "Mail": "mail-pearos",
    "Shortcuts": "shortcuts-pearos",
    # 2026-12-18 (apps pass on ISO 38 + cache5, own VM): the window shows as on the Mac VM (APPS-ON-PEAROS.md)
    "Screen Time": "screentime-pearos", "Batteries": "batteries-pearos", "Memory Slot Utility": "memoryslotutility-pearos",
    "Folder Actions Setup": "folderactionssetup-pearos", "StageManagerOnboarding": "stagemanageronboarding-pearos",
    "Expansion Slot Utility": "expansionslotutility-pearos", "Bluetooth File Exchange": "bluetoothfileexchange-pearos",
    "AddPrinter": "addprinter-pearos", "Directory Utility": "directoryutility-pearos", "DVD Player": "dvdplayer-pearos",
    "Desk View": "deskview-pearos", "Certificate Assistant": "certificateassistant-pearos", "Enhanced Logging": "enhancedlogging-pearos",
    "Apple Diagnostics": "applediagnostics-pearos", "PreviewShell": "previewshell-pearos", "Pro Display Calibrator": "prodisplaycalibrator-pearos",
    "iPhone Mirroring": "phonemirroring-pearos", "Print Center": "printcenter-pearos", "WidgetKit Simulator": "widgetkitsimulator-pearos",
    "Screen Sharing": "screensharing-pearos", "Feedback Assistant": "feedbackassistant-pearos", "FaceTime": "faketime-pearos",
    "Setup Assistant": "setupassistant-pearos", "Journal": "journal-pearos", "Magnifier": "magnifier-pearos", "HanjaTool": "hanjatool-pearos",
    "Accessibility Tutorial": "accessibilitytutorial-pearos", "Panel Editor": "paneleditor-pearos",
    # 2026-12-19: started FROM THE IMAGE (ISO 40, dv20: iso/apps-loop.sh built them), window shown; ~/.pear/apps39/results.log
    "Automator Application Stub": "automatorstub-pearos",
    "BluetoothSetupAssistant": "bluetoothsetupassistant-pearos",
    "BluetoothUIServer": "bluetoothuiserver-pearos",
    "Captive Network Assistant": "captivenetworkassistant-pearos",
    "CinematicFramingOnboardingUI": "cinematicframingonboarding-pearos",
    "ContinuityCaptureOnboardingUI": "continuitycaptureonboarding-pearos",
    "Erase Assistant": "eraseassistant-pearos",
    "CIMFindInputCodeTool": "findinputcode-pearos",
    "50onPaletteServer": "kanapalette-pearos",
    "Problem Reporter": "problemreporter-pearos",
    "Summary Service": "summaryservice-pearos",
    "universalAccessAuthWarn": "universalaccessauthwarn-pearos",
    "VoiceOver Quickstart": "voiceoverquickstart-pearos",
    "WorkoutAlert-Mac": "workoutalert-pearos",
    # 2026-12-19: re-checked on ISO 46 (dv26.iso + cache6.img, own VM): started as alex, window or menu bar item seen (APPS-ON-PEAROS.md)
    "Safari": "pafari-pearos", "Automator": "automator-pearos", "Screenshot": "screenshot-pearos",
    "CoreLocationAgent": "corelocationagent-pearos", "KerberosMenuExtra": "kerberosmenuextra-pearos",
    "PasswordsMenuBarExtra": "passwordsmenubarextra-pearos", "WeatherMenu": "weathermenu-pearos",
}

# picture of our app (cropped PNG made on the macOS virtual machine) by inventory name
PICTURE = {
    "Font Book": "fontbook-grid", "Calculator": "calculator-basic", "Digital Color Meter": "digitalcolormeter-window",
    "Stickies": "stickies-note", "TextEdit": "textedit-document", "Ticket Viewer": "ticketviewer-window",
    "Archive Utility": "archiveutility-settings", "Dictionary": "dictionary-pear", "Script Editor": "scripteditor-window",
    "Activity Monitor": "activitymonitor-window", "Console": "console-window", "Tips": "tips-window",
    "Weather": "weather-window", "Stocks": "stocks-main", "VoiceMemos": "voicememos-window", "Home": "home-window",
    "Clock": "clock-world", "Safari": "pafari-window",
    "Migration Assistant": "migrationassistant-window", "AirPort Utility": "airportutility-window",
    "Boot Camp Assistant": "bootcampassistant-window", "AppleScript Utility": "pearscriptutility-window",
    "FindMy": "findit-signedout", "Freeform": "peeform-boards", "App Store": "pearstore-discover", "Journal": None, "FaceTime": "faketime-window", "iPhone Mirroring": "phonemirroring-window", "Screen Sharing": "screensharing-window", "Accessibility Tutorial": "accessibilitytutorial-window", "Magnifier": "magnifier-window", "Print Center": "printcenter-window", "ColorSync Utility": "colorpinkutility-profiles",
}
# written and built by us, no window or no picture yet
# written but not yet built and checked on a Mac VM with a valid picture: shown as "Not yet" until then
UNVERIFIED = set()
BUILT = {"Apps", "Mission Control", "Siri", "Time Machine", "AirDrop", "All My Files", "Computer", "Network", "Recents",
         "iCloud Drive", "About This Mac", "Screenshot", "DiskImageMounter", "Terminal", "Memory Slot Utility", "Automator Installer"}


def inventory():
    rows = []
    for line in open(DOC, encoding="utf-8"):
        if not line.startswith("| ") or line.startswith("| app") or line.startswith("|---") or line.count("|") < 12:
            continue
        c = [x.strip() for x in line.strip().strip("|").split("|")]
        name, where, ident = c[0], c[1], c[2]
        trademark, ours, status = c[10], c[11], c[12] if len(c) > 12 else ""
        rows.append(dict(name=name, where=where, ident=ident, trademark=trademark, ours=ours, status=status))
    return rows


def path_of(r):
    w = r["where"]
    base = w if w.startswith("/") else PATHS.get(w, "/System/Library/CoreServices/")
    return base.rstrip("/") + "/" + r["name"] + ".app"


def auto_picture(name):
    """pictures are named <slug>-<what>.png (cropped, for the site) with <slug>-<what>-full.png beside them and
    <slug>-apple-*.png for Apple's reference (never used): pick the first window-like one."""
    import glob
    slug = re.sub(r"[^a-z0-9]", "", name.lower())
    names = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(PICS, slug + "-*.png")))
    names = [n for n in names if not n.endswith("-full") and "-apple" not in n and "probe" not in n and "-v0" not in n]
    if not names:
        return None
    for pref in ("window", "main", "basic", "grid", "world"):
        for n in names:
            if n.startswith(slug + "-" + pref):
                return n
    return names[0]


def thumb(key):
    src = os.path.join(PICS, key + ".png")
    if not os.path.exists(src):
        return None
    os.makedirs(OUT, exist_ok=True)
    im = Image.open(src).convert("RGBA")
    big = im.copy()
    big.thumbnail((1400, 1400))
    big.save(os.path.join(OUT, key + ".webp"), quality=84, method=6)
    sm = im.copy()
    sm.thumbnail((360, 240))
    sm.save(os.path.join(OUT, key + "-s.webp"), quality=82, method=6)
    return im.size


CLOCK = ('<svg class="apps-clock" viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" '
         'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" role="img" aria-label="Not yet">'
         '<title>Not yet</title><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.2 2"/></svg>')

CSS = """<style>
.apps-bar{display:flex;flex-wrap:wrap;gap:.75rem;align-items:center;margin-top:1.5rem}
.apps-bar input[type=search]{flex:1 1 16rem;min-width:0;border:1px solid var(--border);border-radius:9999px;padding:.55rem 1rem;font-size:.875rem;background:var(--card);color:var(--card-foreground)}
.apps-bar input[type=search]:focus-visible{outline:2px solid var(--primary);outline-offset:2px}
.apps-chips{display:flex;gap:.4rem;flex-wrap:wrap}
.apps-chips button{cursor:pointer;border:1px solid var(--border);border-radius:9999px;padding:.35rem .85rem;font-size:.8125rem;font-weight:500;background:var(--card);color:var(--card-foreground)}
.apps-chips button[aria-pressed=true]{background:var(--primary);color:var(--primary-foreground);border-color:var(--primary)}
.apps-count{font-size:.8125rem;color:var(--muted-foreground);width:100%}
.apps-box{margin-top:1rem;border:1px solid var(--border);border-radius:.75rem;background:var(--card);color:var(--card-foreground)}
.apps-t{width:100%;border-collapse:collapse;font-size:.875rem;table-layout:fixed}
.apps-t th{position:sticky;top:0;z-index:2;text-align:left;font-weight:600;padding:.7rem .9rem;background:var(--card);border-bottom:1px solid var(--border);font-size:.8125rem;color:var(--muted-foreground)}
.apps-t th:first-child{border-top-left-radius:.75rem}.apps-t th:last-child{border-top-right-radius:.75rem}
.apps-t td{padding:.6rem .9rem;border-bottom:1px solid var(--border);vertical-align:middle}
.apps-t tr:last-child td{border-bottom:0}
.apps-t td:nth-child(3),.apps-t th:nth-child(3){width:132px;text-align:center}.apps-t th:nth-child(1){width:38%}.apps-t td,.apps-t th{overflow-wrap:anywhere}
.apps-n{position:relative;display:inline-block;cursor:help;outline:none}
.apps-n b{font-weight:600}
.apps-n small{display:block;color:var(--muted-foreground);font-size:.72rem;word-break:break-all}
.apps-n::after{content:attr(data-path);position:absolute;left:0;top:calc(100% + 4px);z-index:5;display:none;max-width:min(92vw,28rem);padding:.4rem .6rem;border:1px solid var(--border);border-radius:.5rem;background:var(--popover,var(--card));color:var(--popover-foreground,var(--card-foreground));font:.72rem/1.35 ui-monospace,SFMono-Regular,Menlo,monospace;box-shadow:0 8px 24px -8px #0004;word-break:break-all;white-space:normal;pointer-events:none}
.apps-n:hover::after,.apps-n:focus-visible::after{display:block}
.apps-n:focus-visible{outline:2px solid var(--primary);outline-offset:2px;border-radius:.25rem}
.apps-s{display:inline-flex;flex-wrap:wrap;align-items:center;gap:.4rem;font-size:.78rem;font-weight:500}
.apps-s i{width:8px;height:8px;border-radius:9999px;display:inline-block;background:var(--muted-foreground)}
.apps-s.pear i{background:#16a34a}.apps-s.mac i{background:var(--primary)}
.apps-s em{font-style:normal;color:var(--muted-foreground);font-weight:400}
.apps-our{display:block;font-weight:600;font-size:.875rem}
.apps-todo{color:var(--muted-foreground)}
.apps-nw{font-size:.72rem;color:var(--muted-foreground)}
.apps-clock{display:inline-block;vertical-align:middle;color:var(--muted-foreground);opacity:.8}
.apps-pic{display:inline-block;border:1px solid var(--border);border-radius:.5rem;overflow:hidden;background:var(--muted,var(--card));line-height:0}
.apps-pic img{display:block;width:112px;height:72px;object-fit:contain;transition:transform .3s ease}
.apps-pic:hover img{transform:scale(1.04)}
.apps-t tr[hidden]{display:none}
.apps-none{padding:1.2rem;text-align:center;color:var(--muted-foreground);font-size:.875rem}
.apps-note{margin-top:.75rem;font-size:.78rem;color:var(--muted-foreground)}
@media(max-width:560px){.apps-t td:nth-child(3),.apps-t th:nth-child(3){width:92px}.apps-s em{display:block;width:100%}.apps-pic img{width:80px;height:56px}.apps-t th,.apps-t td{padding:.5rem .55rem}}
@media(prefers-reduced-motion:reduce){.apps-pic img{transition:none}}
</style>"""

JS = """<script>(function(){var q=document.getElementById('apps-q'),rows=[].slice.call(document.querySelectorAll('#apps-body tr')),c=document.getElementById('apps-count'),none=document.getElementById('apps-none'),f='all',bs=[].slice.call(document.querySelectorAll('.apps-chips button'));
function run(){var t=q.value.trim().toLowerCase(),n=0;rows.forEach(function(r){var ok=(f==='all'||r.getAttribute('data-s')===f||(f==='have'&&r.getAttribute('data-s')!=='todo'))&&(!t||r.getAttribute('data-q').indexOf(t)>-1);r.hidden=!ok;if(ok)n++});c.textContent=n+' of '+rows.length+' applications';none.hidden=n>0}
q.addEventListener('input',run);bs.forEach(function(b){b.addEventListener('click',function(){f=b.getAttribute('data-f');bs.forEach(function(x){x.setAttribute('aria-pressed',x===b?'true':'false')});run()})});run()})();</script>"""


def main():
    rows = inventory()
    body = []
    order = {"pear": 0, "mac": 1, "todo": 2}
    counts = {"pear": 0, "mac": 0, "todo": 0}
    for r in rows:
        name, ours = r["name"], r["ours"]
        path = path_of(r)
        status = r["status"].lower()
        key = PICTURE.get(name) or auto_picture(name)
        if name in UNVERIFIED:
            state = "todo"
        elif name in ON_PEAROS:
            state = "pear"
        elif key and os.path.exists(os.path.join(PICS, key + ".png")):
            state = "mac"
        elif name in BUILT or status.startswith("done") or status.startswith("written"):
            state = "mac"
        else:
            state = "todo"
        counts[state] += 1
        shown = name if name in ON_PEAROS and not str(ON_PEAROS[name]).endswith("-pearos") else (ours or name)
        if state == "pear":
            s = '<span class="apps-s pear"><i></i>Runs on pearOS</span>'
        elif state == "mac":
            s = '<span class="apps-s mac"><i></i>Ours <em>· built, tried on a Mac VM</em></span>'
        else:
            s = '<span class="apps-s todo"><i></i>Not yet</span>'
        cell = '<span class="apps-our">%s</span>' % html.escape(shown) if state != "todo" else \
            '<span class="apps-our apps-todo">%s</span>' % html.escape(shown)
        pic = CLOCK if state == "todo" else '<span class="apps-nw">no window</span>'
        if state == "pear" and ON_PEAROS[name]:
            k = ON_PEAROS[name]
            if k.endswith("-pearos") and thumb(k):
                pic = ('<a class="apps-pic" href="../assets/images/bsd/apps/%s.webp" target="_blank" rel="noopener noreferrer">'
                       '<img src="../assets/images/bsd/apps/%s-s.webp" width="112" height="72" loading="lazy" decoding="async" alt="%s on pearOS"></a>'
                       % (k, k, html.escape(name)))
            else:
              pic = ('<a class="apps-pic" href="../assets/images/bsd/%s.webp" target="_blank" rel="noopener noreferrer">'
                   '<img src="../assets/images/bsd/%s-s.webp" width="112" height="72" loading="lazy" decoding="async" alt="%s on pearOS"></a>'
                   % (k, k, html.escape(name)))
        elif key and thumb(key):
            pic = ('<a class="apps-pic" href="../assets/images/bsd/apps/%s.webp" target="_blank" rel="noopener noreferrer">'
                   '<img src="../assets/images/bsd/apps/%s-s.webp" width="112" height="72" loading="lazy" decoding="async" alt="%s, our version, on a Mac VM"></a>'
                   % (key, key, html.escape(shown)))
        q = " ".join([name, shown, r["ident"], path]).lower()
        body.append((order[state], name.lower(),
            '<tr data-s="%s" data-q="%s"><td><span class="apps-n" tabindex="0" data-path="%s" aria-label="%s, location %s">'
            '<b>%s</b><small>%s</small></span></td><td>%s%s</td><td>%s</td></tr>'
            % (state, html.escape(q, quote=True), html.escape(path, quote=True), html.escape(name, quote=True),
               html.escape(path, quote=True), html.escape(name), html.escape(r["ident"]), cell, s, pic)))
    body = [x[2] for x in sorted(body)]
    total = len(rows)
    sec = (
        CSS + '<section class="pb-16 md:pb-28 apps" id="apps"><div class="container max-w-4xl">'
        '<h2 class="text-2xl font-semibold">Applications</h2>'
        '<p class="text-muted-foreground mt-2 text-sm max-w-2xl">The applications of macOS 26 read so far (%d bundles; the list is still being completed until every .app is in it), '
        'and where each one stands in pearOS. Hover or focus a name to see where it lives in the system. '
        'A clock means we have not started it. Pictures are our own version of the app; apart from the ones marked '
        '“Runs on pearOS”, they were made on a macOS virtual machine, and each one is replaced by a pearOS picture '
        'once the app runs there. No Apple files are part of pearOS.</p>'
        '<details class="apps-more" style="margin-top:16px"><summary style="cursor:pointer;font-weight:600;font-size:.875rem;padding:10px 14px;border:1px solid var(--border);border-radius:8px">Show the list of applications</summary>'
        '<div class="apps-bar"><input type="search" id="apps-q" placeholder="Search app or path, e.g. Notes or /System/Library" '
        'aria-label="Search applications by name or path" autocomplete="off">'
        '<div class="apps-chips" role="group" aria-label="Filter"><button type="button" data-f="all" aria-pressed="true">All</button>'
        '<button type="button" data-f="have" aria-pressed="false">Ours (%d)</button>'
        '<button type="button" data-f="pear" aria-pressed="false">On pearOS (%d)</button>'
        '<button type="button" data-f="todo" aria-pressed="false">Not yet (%d)</button></div>'
        '<div class="apps-count" id="apps-count" aria-live="polite"></div></div>'
        '<div class="apps-box"><table class="apps-t"><thead><tr><th scope="col">App</th><th scope="col">pearOS</th>'
        '<th scope="col">Picture</th></tr></thead><tbody id="apps-body">%s</tbody></table>'
        '<div class="apps-none" id="apps-none" hidden>No application matches.</div></div>'
        '<p class="apps-note">Locations are where the application sits in macOS 26.7.2; pearOS keeps the same paths. '
        'Name changes follow the trademark list (for example Safari is Pafari).</p></details>%s</div></section>'
        % (total, counts["mac"] + counts["pear"], counts["pear"], counts["todo"], "".join(body), JS)
    )
    block = "<!--apps:begin-->" + sec + "<!--apps:end-->"
    s = open(PAGE, encoding="utf-8").read()
    if "<!--apps:begin-->" in s:
        s = re.sub(r"<!--apps:begin-->.*?<!--apps:end-->", lambda m: block, s, flags=re.S)
    else:
        marker = '<section class="pb-16 md:pb-28" id="new16">'
        assert marker in s, "marker not found"
        s = s.replace(marker, block + marker, 1)
    open(PAGE, "w", encoding="utf-8").write(s)
    print("rows", total, counts)


main()
