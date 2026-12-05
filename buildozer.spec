[app]
title = Gym Tracker
package.name = gymtracker
package.domain = org.example
version = 0.1.0
source.dir = .
source.include_exts = py,png,jpg,jpeg,webp,kv
source.exclude_dirs = gymvenv,tools,tests,.buildozer-global,.build-tools,__pycache__
requirements = python3==3.12.16,hostpython3==3.12.16,kivy==2.3.1,openssl,sqlite3,pyjnius,android
orientation = portrait
fullscreen = 0
android.api = 36
android.minapi = 24
android.ndk_api = 24
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True
android.sdk_path = /home/vanhohenheim/.buildozer/android/platform/android-sdk
# Stable package id. Buildozer 1.6.0 otherwise selects 38.0.0-rc1 and
# requests build-tools;38.0.0rc1, which sdkmanager does not publish.
android.build_tools_version = 36.1.0
android.accept_sdk_license = True
p4a.branch = master
[buildozer]
log_level = 2
warn_on_root = 0
