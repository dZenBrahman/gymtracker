[app]
title = Gym Tracker
package.name = gymtracker
package.domain = org.example
version = 0.1.0
source.dir = .
source.include_exts = py,png,jpg,jpeg,webp,kv
source.exclude_dirs = gymvenv,tools,tests,.buildozer-global,.build-tools,__pycache__
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.api = 35
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True
[buildozer]
log_level = 2
warn_on_root = 0
