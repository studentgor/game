[app]
title = THE JOUST
package.name = thejoust
package.domain = org.joustgame

source.dir = .
source.include_exts = py,png,jpg,kv,atlas

version = 0.9.2
requirements = python3,kivy==2.3.1

orientation = all
fullscreen = 0

android.permissions = INTERNET
android.api = 34
android.skip_update = True
android.build_tools_version = 34.0.0
android.minapi = 24
android.ndk = 27c
android.sdk_path = /usr/local/lib/android/sdk
android.ndk_path = /usr/local/lib/android/sdk/ndk/27.3.13750724

android.archs = arm64-v8a
android.allow_backup = True

p4a.branch = release-2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
