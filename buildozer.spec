[app]
title = Gym Tracker
package.name = gymtracker
package.domain = org.example
version = 0.3.1
source.dir = .
source.include_exts = py,png,jpg,jpeg,webp,kv
source.exclude_dirs = .gymvenv,tools,tests,.buildozer-global,.build-tools,__pycache__,main.onefile-build,main.dist,main.build,main.installer-build,.git,.gitignore,.claude,.codex,.agents,AGENTS.md,AUTOPILOT-GOAL.md,CLAUDE.md
requirements = python3==3.11.16,hostpython3==3.11.16,kivy==2.3.1,openssl,sqlite3,pyjnius,android,filetype,xlwt==1.3.0
orientation = portrait
fullscreen = 0
android.api = 36
android.minapi = 28
android.ndk_api = 28
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True
android.sdk_path = /home/vanhohenheim/.buildozer/android/platform/android-sdk
# Stable package id. Buildozer 1.6.0 otherwise selects 38.0.0-rc1 and
# requests build-tools;38.0.0rc1, which sdkmanager does not publish.
android.build_tools_version = 36.1.0
android.accept_sdk_license = True
p4a.branch = v2024.01.21
[buildozer]
log_level = 2
warn_on_root = 0
