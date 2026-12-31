[app]
title = THIKER - ذِكْر
package.name = thiker
package.domain = org.thiker.app
source.dir = .
source.include_exts = py,kv,json,png,jpg,ttf,atlas
version = 1.0.0
requirements = python3,kivy,requests,arabic-reshaper,python-bidi
orientation = portrait
fullscreen = 0
android.permissions = INTERNET
android.accept_sdk_license = True
android.api = 35
android.minapi = 23
android.archs = arm64-v8a, armeabi-v7a

[buildozer]
log_level = 2
warn_on_root = 1
