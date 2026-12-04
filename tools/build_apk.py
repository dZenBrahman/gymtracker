"""Build with python-for-android installed in the active environment."""
import os
from pathlib import Path
import pythonforandroid
from buildozer import Buildozer
from buildozer.targets.android import TargetAndroid

root = Path(__file__).resolve().parents[1]
os.chdir(root)
Buildozer.global_buildozer_dir = property(lambda self: str(root / '.buildozer-global'))
# pip has already installed p4a and its dependencies; a wheel has no setup.py.
TargetAndroid._install_p4a = lambda self: None
builder = Buildozer()
builder.config.set('app', 'android.minapi', '24')
builder.config.set('app', 'android.ndk_api', '24')
builder.config.set('app', 'p4a.source_dir', str(Path(pythonforandroid.__file__).resolve().parent.parent))
builder.run_command(['android', 'debug'])
