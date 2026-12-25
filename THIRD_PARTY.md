# Third-party components

SideNote's own source is distributed under MIT. The portable build incorporates
Python, PySide6 Essentials, Shiboken6, Qt and PyInstaller bootloader components,
which are not relicensed under MIT.

- Python: Python Software Foundation License — https://www.python.org/psf/license/
- Qt for Python (PySide6/Shiboken6) and Qt libraries: LGPL/GPL/commercial licensing,
  depending on the component and distribution — https://doc.qt.io/qtforpython-6/licenses.html
- Qt open-source obligations: https://www.qt.io/licensing/open-source-lgpl-obligations
- Corresponding Qt for Python source: https://code.qt.io/cgit/pyside/pyside-setup.git/
- Corresponding Qt source: https://code.qt.io/cgit/qt/
- PyInstaller: GPL with special bootloader exception — https://pyinstaller.org/en/stable/license.html

The build uses an onedir distribution so the shared Qt libraries are separate.
The build script includes installed distribution licence metadata where available.
Before distributing a binary, verify the exact component versions and licence
texts and fulfil their source, notice, and replacement requirements. This file
is not a replacement for those obligations.
