# CARP Virtual Camera — Step-by-Step Plan

## Goal
Build a Windows 11 virtual camera named "CARP Virtual Camera" that works in Discord/Telegram/Zoom without OBS or Unity.

## What We're Building
A COM DLL (VirtualCameraMediaSource.dll) that Windows loads as a camera source. CARP feeds frames to it via a pipe. The DLL is registered machine-wide so the Frame Server service can find it.

## Prerequisites
- Windows 11 VM (VirtualBox)
- Visual Studio 2022 Community (download: https://aka.ms/vs/17/release/vs_community.exe)
- Windows 11 SDK (installed with VS 2022)
- .NET Framework 4.8 Developer Pack (for the systray app)
- Microsoft Windows-Camera sample cloned at `C:\Users\PC\Downloads\Windows-Camera\Windows-Camera-master`

## Phase 1: Build & Run the Microsoft Sample (Baseline Test)

### Step 1: Install Visual Studio 2022
1. Run the VS 2022 installer
2. Select these workloads:
   - ✅ Desktop development with C++
   - ✅ Universal Windows Platform development
3. In Individual components, also check:
   - ✅ .NET Framework 4.8 targeting pack
   - ✅ .NET Framework 4.8 SDK
4. Click Install, wait for completion

### Step 2: Open the Sample Solution
1. Open `C:\Users\PC\Downloads\Windows-Camera\Windows-Camera-master\Samples\VirtualCamera\VirtualCameraSample.sln`
2. In Solution Explorer, you should see these projects:
   - CameraKsPropertyHelper
   - VirtualCameraManager_WinRT
   - VirtualCameraMediaSource
   - VirtualCameraManager_App
   - VirtualCamera_Installer
   - VirtualCameraTest
   - VirtualCameraSystray

### Step 3: Build in Order
Build each project (right-click → Build) in this exact order:
1. **CameraKsPropertyHelper** (creates .winmd metadata)
2. **VirtualCameraManager_WinRT** (creates .winmd metadata)
3. **VirtualCameraMediaSource** (builds the DLL)
4. **VirtualCameraSystray** (builds the systray helper)
5. **VirtualCameraManager_App** (builds the UWP app)

### Step 4: Add the DLL to the UWP App Package
This is critical — the DLL must be included in the app package.

1. In Solution Explorer, right-click **VirtualCameraManager_App** → **Add** → **Existing Item**
2. Navigate to `C:\Users\PC\Downloads\Windows-Camera\Windows-Camera-master\Samples\VirtualCamera\x64\Debug\`
3. Select **VirtualCameraMediaSource.dll**
4. Click on the added DLL file in Solution Explorer
5. In Properties (bottom-right), set:
   - **Build Action**: Content
   - **Copy to Output Directory**: Copy if newer

### Step 5: Deploy and Run
1. Right-click **VirtualCameraManager_App** → **Deploy**
2. Press **F5** to run the UWP app
3. Click "Add a new virtual camera"
4. Fill in: Name=CARP Virtual Camera, Lifetime=System, Access=Current User, Wrap=unchecked
5. Click Create — should say "Success"

### Step 6: Verify in Discord
1. Restart Discord completely
2. Open Discord → Settings → Voice & Video → Camera
3. Look for "CARP Virtual Camera" or "SWVCamMediaSource"

## Phase 2: Wire CARP Frames into the DLL

### Step 7: Understand the DLL Structure
The key file is `VirtualCameraMediaSource/SimpleMediaSource.cpp`. It generates synthetic frames. We need to replace this with a reader that gets frames from CARP.

### Step 8: Design the Frame Transport
Use a named pipe: CARP writes frames to `\\.\pipe\CARP_VirtualCamera`, DLL reads from it.
Protocol: [4 bytes: width] [4 bytes: height] [4 bytes: format] [N bytes: frame data]

### Step 9: Modify the DLL
1. Open `SimpleMediaSource.cpp`
2. Replace synthetic frame generation with a pipe reader
3. Handle disconnection gracefully (return black frames or last frame)

### Step 10: Rebuild and Test
1. Rebuild VirtualCameraMediaSource
2. Rebuild VirtualCameraManager_App
3. Deploy and run the UWP app
4. Run CARP and enable virtual camera output
5. Check Discord for "CARP Virtual Camera"

## Phase 3: Bundle into CARP Installer

### Step 11: Create the CARP Installer
The CARP installer needs to:
1. Copy VirtualCameraMediaSource.dll to `C:\Program Files\CARP\`
2. Register the CLSID in HKLM (machine-wide)
3. Include the UWP package or register the WinRT component
4. Install the helper app that creates/removes the camera

### Step 12: Add Helper App
Create a small Windows app that:
- Creates the camera on startup (MFCreateVirtualCamera + Start)
- Shows status (ready/sending/not started)
- Removes the camera on exit
- Lives in the system tray

### Step 13: Test End-to-End
1. Install CARP on a fresh Windows 11 VM
2. Open CARP → enable virtual camera
3. Open Discord → pick "CARP Virtual Camera"
4. Verify video comes through

## Key Files
- `Samples/VirtualCamera/VirtualCameraMediaSource/SimpleMediaSource.cpp` — frame source
- `Samples/VirtualCamera/VirtualCameraMediaSource/dllmain.cpp` — DLL entry point
- `Samples/VirtualCamera/VirtualCameraManager_App/` — UWP registration app
- `tools/vcam-spike/create-camera.cpp` — camera creation (reference)
- `docs/VIRTUAL-CAMERA-PLAN.md` — this plan

## License
The camera DLL contains code derived from Microsoft's Windows-Camera sample (MIT license). Keep the original copyright headers and add a note in README.

## Troubleshooting

### -2147467259 (E_FAIL / Unspecified error)
- The WinRT component isn't properly registered
- The DLL isn't included in the app package
- Solution: Make sure VirtualCameraMediaSource.dll is added as Content with "Copy if newer"
- Make sure all 5 projects are built in order before deploying

### Camera doesn't appear in Discord
- Discord only lists cameras at startup — restart Discord
- The Frame Server service might not be running — `net start FrameServer`
- The DLL might not be loading — check Event Viewer

### Black frames / no video
- CARP might not be sending frames
- The pipe might not be connected
- Check the helper app status
