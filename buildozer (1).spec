[app]
title = Tecmo NCAA 2026 Dynasty
package.name = tecmoncaa2026
package.domain = org.tecmodvnasty
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,ico,ttf
version = 1.0.0
requirements = python3,pygame
orientation = landscape
fullscreen = 1

android.permissions = INTERNET
android.api = 33
android.minapi = 21
android.ndk = 25b
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
