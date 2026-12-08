"""Inicia o Blue Media Down de forma independente do terminal.

Cria um atalho (.lnk) para o pythonw com os argumentos pedidos e o abre pelo
Explorer. Assim o app (e o tray) é lançado pelo shell do Windows, fora do Job
Object do terminal/shell que rodou o .bat — fechar o terminal não mata o app.
"""

import base64
import os
import sys
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(HERE, "bluemedia.py")
LNK = os.path.join(HERE, "_bluemedia.lnk")
ICON = os.path.join(HERE, "assets", "icon.ico")
CREATE_NO_WINDOW = 0x08000000


def _pythonw():
    candidate = os.path.join(HERE, ".venv", "Scripts", "pythonw.exe")
    if os.path.exists(candidate):
        return candidate
    exe = sys.executable
    pw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    return pw if os.path.exists(pw) else exe


def _ps_quote(value):
    return "'" + value.replace("'", "''") + "'"


def _make_shortcut(args):
    arg_line = '"' + APP + '"'
    if args:
        arg_line += " " + " ".join('"' + a + '"' for a in args)

    script = (
        "$w=New-Object -ComObject WScript.Shell;"
        f"$s=$w.CreateShortcut({_ps_quote(LNK)});"
        f"$s.TargetPath={_ps_quote(_pythonw())};"
        f"$s.Arguments={_ps_quote(arg_line)};"
        f"$s.WorkingDirectory={_ps_quote(HERE)};"
        f"$s.IconLocation={_ps_quote(ICON)};"
        "$s.WindowStyle=1;$s.Save()"
    )
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
         "-EncodedCommand", encoded],
        creationflags=CREATE_NO_WINDOW,
        check=False,
    )


def _fallback_spawn(args):
    base = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    breakaway = 0x01000000  # CREATE_BREAKAWAY_FROM_JOB
    for flags in (base | breakaway, base):
        try:
            subprocess.Popen(
                [_pythonw(), APP, *args],
                cwd=HERE,
                creationflags=flags,
                close_fds=True,
            )
            return
        except OSError:
            continue


def main():
    args = sys.argv[1:]

    if sys.platform != "win32":
        subprocess.Popen([_pythonw(), APP, *args], cwd=HERE, close_fds=True)
        return

    try:
        _make_shortcut(args)
        if os.path.exists(LNK):
            subprocess.Popen(["explorer.exe", LNK])
            return
    except Exception:
        pass

    _fallback_spawn(args)


if __name__ == "__main__":
    main()
