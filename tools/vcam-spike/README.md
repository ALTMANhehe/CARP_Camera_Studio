# Spike: get one virtual camera working with no OBS

This is the first real task. It does not involve CARP at all. If this fails,
the whole idea fails, so we find out now with a 20-minute experiment.

Goal: on a Windows 11 machine, produce a camera that Discord can pick, using
Microsoft's own sample instead of OBS or Unity.

## What you need

- Windows 11 (build 22000 or newer). Windows 10 will not work with this API.
- Visual Studio 2022 with the "Desktop development with C++" workload, plus the
  Windows SDK.
- Git (to fetch the sample), plus the NuGet package restore so the header
  libraries (`wil/...`, `winrt/...`) are available.

Note: the sample pulls two header-only packages through NuGet (CppWinRT and
the Windows Implementation Library). If the build complains about missing
`wil/...` or `winrt/...`, the restore step did not run.

## 1. Get and build the sample

```bat
git clone https://github.com/microsoft/Windows-Camera.git
cd Windows-Camera\Samples\VirtualCamera
```

Build, in this order (Release x64 unless told otherwise):

1. `VirtualCameraMediaSource` — the camera DLL.
2. `VirtualCamera_Installer` — the installer that deploys and registers it.
3. `VirtualCamera_MSI` — packages the two above into an MSI.
4. `VirtualCameraManager_App` — the app that creates and removes cameras.
   (`VirtualCameraManager_WinRT` and `VirtualCameraSystray` are dependencies of
   it; build them if the app needs them.)

If a step fails, follow the sample's own README in the same folder before
changing anything. Record the exact error. The two known pitfalls are (a) the
NuGet restore not running, so `wil`/`winrt` headers are missing, and (b) the
installer needing admin.

Install:

1. Run `VirtualCamera_MSI` and install it (this may ask for admin).
2. Install/publish `VirtualCameraManager_App` (deploy or sideload it).

## 2. Create a camera

Open `VirtualCameraManager_App` and use its "+" to create a virtual camera.
Pick the sample's synthetic/simple source if it is offered. The name it creates
is something like "<name> – Windows Virtual Camera".

## 3. Check it, in this order

1. Windows Camera app — pick the new camera. You should see the test pattern.
2. A browser page that lists cameras (any webcam test page) — same check.
3. Discord — Settings → Voice & Video → Camera. If it is not there, restart
   Discord. Then start a call or a voice channel and confirm the video arrives
   (the local preview can look right while the remote side gets nothing; check
   with a second account or a friend if possible).

## Pass / fail

Pass = the camera appears in Discord and the other side of a call receives
video.

Fail, and what to write down:

- camera does not appear at all (note: error text, and whether the manager app
  says it was created)
- appears in Windows Camera app but not in Discord (note Discord version)
- appears in Discord but the other side sees a black frame or nothing
- manager app errors (copy the message)

## Useful logs and debug scripts

- `Scripts/Debug-FrameServer.ps1` and `Debug-FrameServerMonitor.ps1` in the
  sample folder — attach/trace the Frame Server service if the camera exists
  but no frames arrive.
- ETW tracing is what the sample uses for the DLL, since the DLL runs inside a
  service. If frames are missing, this is the first place to look.

## What "done" looks like here

Not "CARP works". Just this: one camera, created by the sample, that Discord
receives video from. Everything after that depends on this being true.

## What to send back

1. Which step you stopped at (build / install / create camera / Discord check).
2. The exact error text if anything failed.
3. Pass or fail for the Discord remote-side check, and the Discord version.
4. Your Windows build number (`winver`).

That result decides the next move. If it passes, we change the sample so it
sends CARP's frames instead of its own test pattern. If it fails, we look at
whether a different base (DirectShow filter, another sample) is worth it.
