# Stock Chromium build trial

The question was how long a small toolbar edit takes after the first build. The checkout was Chromium 159.0.8154.112 with pinned depot_tools. Both targets used local compilation, 10 jobs, no remote cache, `is_debug=false` and `symbol_level=0`. Linux used component linking. Android used the x86-64 emulator target. The test host used 16 cores and NVMe storage.

## Results

Measured wall time around `autoninja`, excluding GN generation, app launch and installation. These are individual observations. Large shared headers, engine updates or changed compiler flags can invalidate substantially more work.

| Run | Time | Observation |
| --- | ---: | --- |
| Linux first build | 1 h 23 min 18 s | 57,297 steps, 18.75 GiB peak scope memory |
| Linux unchanged | 2.69 s | Zero steps |
| Linux C++ reload tooltip | 6.80 s | One compile and one link, repeat 6.60 s |
| Linux WebUI reload tooltip | 4.66 s | 11 steps, reverse 4.75 s |
| Android first build | 1 h 19 min 34 s | 61,325 steps, 20.00 GiB peak scope memory |
| Android unchanged | 2.55 s | Zero steps |
| Android toolbar with optimization and checks | 65.64 s | APK ready at 45.47 s, lint finished later |
| Switch Android to quick mode | 170.74 s | Same build directory, 4,275 steps |
| Android quick toolbar label | 4.64 s | Six steps, reverse 4.56 s |
| Quick APK incremental install | 0.87 s | Android reported 0.83 s cold launch to first activity |
| Restore optimized APK and static checks | 257.07 s | Includes switching back from quick mode |

The checkout with both output trees occupied about 61 GiB, plus 1.1 GiB for depot_tools and separate user caches. The shallow clone took about 2 min 46 s. Dependency sync took 275 s and hooks took 16 s. The first Linux and Android compiles averaged about 10.3 and 10.5 CPU equivalents respectively. Scope peaks include file cache. Ten-second samples observed at most 0.75 GiB build swap on Linux and 0.38 GiB on Android. Keep the hard cap in place. These measurements do not predict thermal performance, battery use or release package size.

## Verification

Run `bash -n tools/browser` and `shellcheck -x tools/browser tests/linux-smoke`. Run the normal builds once and rerun each without edits. Inspect the corresponding timestamped logs and stats. The small probes below change only their named target and refuse unexpected source content. Always reverse a probe before changing pins or sharing a build.

### Linux

With Xvfb, xauth, xdotool and ImageMagick available, run `tests/linux-smoke stock`. It launches the built binary on a virtual display with a temporary profile, checks for a title computed by local JavaScript and captures the reload tooltip. No personal session is required.

```sh
tests/toolbar-probe webui apply
tools/browser linux
tests/linux-smoke webui
tests/toolbar-probe webui reverse
tools/browser linux
```

Inspect the screenshot under `.work/logs/` for the prefix “Browser test”. Repeat with probe `linux` and smoke mode `native` for the C++ implementation. The default launch displayed the WebUI tooltip on this revision. The first native edit compiled but was visible only when selecting the native toolbar.

### Android

```sh
tools/browser android-emulator --quick
tests/toolbar-probe android apply
tools/browser android-emulator --quick
# Verify the temporary label in the test emulator before reversing.
tests/toolbar-probe android reverse
tools/browser android-emulator --quick
tools/browser android-emulator
```

Use an isolated test AVD and explicitly check its identity before installation. The trial used API 36. The APK is stock org.chromium.chrome. Use a local page over ADB reverse, decline notification access and inspect the accessibility tree. The bottom Home button changed from “Open the home page” to “Edit homepage”. An initial edit to the older HomeButton path took 62 s but did not affect this toolbar. The successful probe changes the bottom bar action registry. For the optimized run we also reversed that first attempt, so its 65.64 s included two changed Java files.

The trial exercised local page rendering, script execution, navigation and a toolbar edit. It did not test an upstream version migration, production signing, automatic updates or desktop extension compatibility. The phone was left untouched.

After reversing the probes, the regular Android build passed with optimization and lint. The signed development APK was about 500 MiB. On the isolated emulator, the original accessibility label returned, JavaScript rendered the expected result, a local link opened the next page and Back restored the first page. The test package, local test server and port forwarding were removed. The desktop binary also passed the local rendering smoke test after restoration.

For rapid changes, keep the Linux component output and stay in one Android mode for a batch of edits. Use normal Android checks at milestones. A production device build and a second upstream revision need their own measurements.

Resyncing the pinned checkout took 39.15 s plus 1.35 s for hooks. Both subsequent builds reported zero steps, taking 1.95 s on Linux and 2.20 s on Android.
