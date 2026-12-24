"""Things Nova can do to the PC."""
import ctypes, json, os, subprocess, sys, time, urllib.parse, webbrowser, winreg
from pathlib import Path
import cv2, numpy as np, pyautogui

MODEL = os.getenv("NOVA_MODEL", "claude-sonnet-5-6")
HERE = Path(__file__).parent
WORK = Path.home() / "NovaFiles"
WORK.mkdir(exist_ok=True)
BACKUP = WORK / "theme_backup.json"
KEY = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
pyautogui.FAILSAFE = True  # slam the mouse into the top-left corner to abort

# mood: (wallpaper colour in BGR, speech rate, light mode)
MOODS = {"neutral": ((90, 30, 60), 1, 0), "happy": ((40, 170, 250), 2, 1),
         "sad": ((110, 70, 40), -1, 0), "stressed": ((90, 110, 50), -1, 0),
         "excited": ((150, 50, 220), 3, 0)}
mood = "neutral"

def _set_light(apps, system):
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, "AppsUseLightTheme", 0, winreg.REG_DWORD, apps)
        winreg.SetValueEx(k, "SystemUsesLightTheme", 0, winreg.REG_DWORD, system)
    ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "ImmersiveColorSet", 2, 1000, None)

def _set_wallpaper(path):
    ctypes.windll.user32.SystemParametersInfoW(20, 0, str(path), 3)

def apply_theme():
    if not BACKUP.exists():
        buf = ctypes.create_unicode_buffer(520)
        ctypes.windll.user32.SystemParametersInfoW(0x73, 520, buf, 0)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            light = [winreg.QueryValueEx(k, n)[0] for n in ("AppsUseLightTheme", "SystemUsesLightTheme")]
        BACKUP.write_text(json.dumps({"wallpaper": buf.value, "light": light}))
    colour, _, light = MOODS[mood]
    ramp = np.linspace(0.25, 1.0, 1080).reshape(-1, 1, 1)
    image = (ramp * np.array(colour).reshape(1, 1, 3)).repeat(1920, axis=1).astype(np.uint8)
    path = WORK / f"wall_{mood}.bmp"
    cv2.imwrite(str(path), image)
    _set_wallpaper(path)
    _set_light(light, light)

def restore_theme():
    if BACKUP.exists():
        old = json.loads(BACKUP.read_text())
        _set_wallpaper(old["wallpaper"])
        _set_light(*old["light"])
        BACKUP.unlink()

def confirm(action):
    return input(f"\n*** Nova wants to: {action}\nAllow? (y/n): ").strip().lower() == "y"

def set_mood(value):
    global mood
    mood = value if value in MOODS else "neutral"
    apply_theme()
    return "Mood set"

def open_app(name):
    pyautogui.press("win"); time.sleep(0.8)
    pyautogui.write(" ".join(name.split()), interval=0.03); time.sleep(1)
    pyautogui.press("enter"); time.sleep(2)
    return "Searched Start and pressed Enter; not verified that it opened"

def open_url(url):
    if not url.startswith(("http://", "https://")):
        return "Only web links are allowed"
    webbrowser.open(url)
    return "Opened"

def draft_email(to, subject, body):
    q = urllib.parse.urlencode({"subject": subject, "body": body}, quote_via=urllib.parse.quote)
    webbrowser.open(f"mailto:{urllib.parse.quote(to)}?{q}")
    return "Draft opened; the user must press Send"

def write_file(name, content):
    path = WORK / Path(name).name
    if path.exists() and not confirm(f"overwrite {path}"):
        return "User refused"
    path.write_text(content, encoding="utf-8")
    return f"Saved {path}"

def run_python(name):
    path = WORK / Path(name).name
    if not confirm(f"run {path} (open it and check it first)"):
        return "User refused"
    subprocess.Popen([sys.executable, str(path)], cwd=WORK)
    return "Started; errors will show in the console"

def run_powershell(command):
    if not confirm(f"run PowerShell: {command}"):
        return "User refused"
    r = subprocess.run(["powershell", "-NoProfile", "-Command", command],
                       capture_output=True, text=True, timeout=60)
    return (r.stdout + r.stderr)[-4000:] or f"Exit code {r.returncode}"

def type_text(text):
    if not confirm(f"type: {text!r}"):
        return "User refused"
    print("Click the target window. Typing in 4 seconds."); time.sleep(4)
    pyautogui.write(text, interval=0.01)
    return "Typed"

def press_keys(keys):
    if not confirm(f"press {'+'.join(keys)}"):
        return "User refused"
    print("Click the target window. Pressing in 4 seconds."); time.sleep(4)
    pyautogui.hotkey(*keys)
    return "Pressed"

def _schema(name, desc, **props):
    return {"name": name, "description": desc, "input_schema": {
        "type": "object", "properties": props, "required": list(props)}}

S = {"type": "string"}
SCHEMAS = [
    _schema("set_mood", "Match theme and voice to the user's mood", value={**S, "enum": list(MOODS)}),
    _schema("open_app", "Open an installed app by name", name=S),
    _schema("open_url", "Open a web page", url=S),
    _schema("draft_email", "Open an email draft", to=S, subject=S, body=S),
    _schema("write_file", "Save code or text into NovaFiles", name=S, content=S),
    _schema("run_python", "Run a Python file from NovaFiles", name=S),
    _schema("run_powershell", "Run a PowerShell command", command=S),
    _schema("type_text", "Type into the focused window", text=S),
    _schema("press_keys", "Press a keyboard shortcut", keys={"type": "array", "items": S}),
]

def run(name, args):
    try:
        if name not in {s["name"] for s in SCHEMAS}:
            return "Unknown tool"
        return str(globals()[name](**args))
    except Exception as e:
        return f"Error: {e}"
