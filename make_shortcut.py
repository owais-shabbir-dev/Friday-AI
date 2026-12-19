"""Desktop par 'Friday' ka shortcut banata hai (icon samet). Chalao: python make_shortcut.py"""
import os
import subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
pyw = os.path.join(ROOT, "venv", "Scripts", "pythonw.exe")
ps = ("$d=[Environment]::GetFolderPath('Desktop');"
      "$s=(New-Object -ComObject WScript.Shell).CreateShortcut(\"$d\\Friday.lnk\");"
      f"$s.TargetPath='{pyw}';$s.Arguments='friday_app.py';$s.WorkingDirectory='{ROOT}';"
      f"$s.IconLocation='{os.path.join(ROOT, 'friday.ico')}';$s.Save()")
subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
print("Desktop par Friday ka shortcut ban gaya.")