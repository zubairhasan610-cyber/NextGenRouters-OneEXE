NextGen Routers | LemurLab QManager Installer
=============================================

Windows build
-------------
1. Install Python 3 on Windows (include Tcl/Tk).
2. Install PyInstaller once:  py -m pip install pyinstaller
3. Double-click build.bat.
4. The executable will be created at:
   dist\NextGen-Routers-LemurLab-Installer.exe

The build step needs PyInstaller. Internet is needed only if it is not already installed.

Installer flow
--------------
- Modern, minimalist NextGen Routers interface.
- Installer access key is hidden while typing.
- Customer enters their own router IP address.
- Installer connects to the router over Telnet, uploads qm_s.tar.gz,
  verifies SHA-256, runs the package installer, and attempts the configured
  administrator password update after a successful package install.
- Phone / WhatsApp support: +8801757986418
- YouTube channel: Prime Journal
  https://youtube.com/@primejournal1515?si=4-x6W3OZ_a2w1jNh

Important security notes
------------------------
- Use only on a router you own or are authorized to administer.
- Telnet is unencrypted. Use only on a trusted local network.
- The router's initial login and post-install password are embedded in the
  installer logic and can be recovered by inspecting/reversing the program.
  Do not distribute this build as a secure credential vault.
- The post-install administrator password update is attempted, but must be
  verified on the actual router. This package has not been tested on every
  OWA500N firmware version.
- This environment cannot compile a native Windows EXE. Build on Windows.
