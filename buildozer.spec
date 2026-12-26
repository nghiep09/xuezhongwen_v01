[app]
title = xuezhongwen
package.name = hoctiengtrung
package.domain = vn.tuhoc
source.dir = .
source.include_exts = py,json,otf,txt,png
source.exclude_patterns = requirements-desktop.txt,*.pyc
source.exclude_dirs = tests,docs,.git,.github,.venv,venv,__pycache__,.ruff_cache,.pytest_cache,bin,dist,build
version = 0.71
requirements = python3,kivy==2.3.1,openpyxl==3.1.5,et_xmlfile,pyjnius
presplash.filename = assets/startup.png
android.presplash_color = #FCF8F5
icon.filename = assets/app_icon.png
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,RECORD_AUDIO
android.api = 34
android.minapi = 24
android.ndk_api = 24
android.ndk = 28c
android.archs = arm64-v8a
android.accept_sdk_license = True
android.add_src = android_src
android.extra_manifest_xml = ./tts_queries.xml
android.debug_artifact = apk
p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 0
