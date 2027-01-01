# Dovie’s Browser

A Chromium fork for Linux and Android. Browser Mods owns all mod settings, rules and defaults. The Linux pilot supplies recent-tab key events, three- and four-modifier shortcuts, deferred background session restore, per-site dark preferences and background tabs for selected openers. Ordinary Chrome retains the extension workflow. Android currently builds upstream Chromium.

[Browser Mods standard](docs/browser-mods.md) · [Build measurements](BUILD-TRIAL.md)

## Checkout

This repository tracks the upstream revision, tooling and reviewed patches. Chromium and its dependencies live in an ignored checkout under `.work/checkout/src`.

Use x86-64 Linux with systemd user scopes, Git, curl, Python 3, GNU time, util-linux and the dependencies listed in the [Linux](https://chromium.googlesource.com/chromium/src/+/main/docs/linux/build_instructions.md) and [Android](https://chromium.googlesource.com/chromium/src/+/main/docs/android_build_instructions.md) guides. Budget 200 GiB of free space. The helper runs upstream tools and downloads dependencies but never installs system packages or deploys the results.

```sh
tools/browser sync
tools/browser patch
tools/browser linux
tools/browser android-emulator
```

Each invocation uses a low-priority scope limited to 12 logical CPUs of aggregate time, a 20 GiB memory pressure threshold, a 24 GiB memory limit and 1 GiB swap. Compilation uses 10 local jobs. See `.work/logs/` for timings and logs. The scope peak includes all processes in the invocation and charged file cache.

## Development

Keep the build directories between changes. Repeat the platform command for an incremental build. Outputs under `.work/checkout/src/out/` use upstream branding and development settings.

| Command | Output |
| --- | --- |
| `tools/browser linux` | `linux/chrome` with component linking |
| `tools/browser android-emulator` | `android-emulator/apks/ChromePublic.apk` for x86-64 |
| `tools/browser android-emulator --quick` | Same APK with Java optimization and static analysis deferred |
| `tools/browser android` | `android/apks/ChromePublic.apk` for ARM64 |

Use quick mode for a series of emulator edits. Changing modes has a one-time rebuild cost. Run the regular command again before accepting the result. Keep the entire Linux output directory together. A component build depends on its sibling libraries.

Keep the Chromium pins in `upstream.env`. Verify the tag against its commit before updating. Use a fresh checkout to test an update, replay any reviewed patches and verify both targets before advancing the pins. Preserve work in the ignored checkout by exporting changes for review in this repository. Keep secrets, build artifacts and profiles out of Git. Security updates, signing and delivery need separate verification before daily use.

## Linux pilot checks

Run `tests/linux-mods` after building. Install Xvfb, xauth and xdotool first. The test uses two generated extensions, temporary profiles, an isolated X server and a loopback server. It does not require a separate repository, a signed extension or a browser account. Run `tests/linux-smoke stock` with ImageMagick installed for a rendering check.

The test build accepts `--dovie-test-mods` only for selecting an unpacked test identity by absolute path in a separate user data directory. Never use this with a daily profile. Official builds exclude this override. Feature controls belong exclusively to Browser Mods. No distribution or automatic security update channel is configured.

The patch contains upstream Chromium context covered by the [Chromium license](patches/CHROMIUM-LICENSE).
