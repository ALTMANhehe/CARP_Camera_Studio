#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfvirtualcamera.h>
#include <propvarutil.h>
#include <iostream>

#pragma comment(lib, "mf.lib")
#pragma comment(lib, "mfplat.lib")
#pragma comment(lib, "mfuuid.lib")
#pragma comment(lib, "mfreadwrite.lib")
#pragma comment(lib, "mfsensorgroup.lib")
#pragma comment(lib, "propsys.lib")

// Custom DEVPKEYs used by Microsoft's sample
// {6AC1FBF7-45F7-4E06-BDA7-F817EBFA04D1}
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_SourceId   = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 4 };
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_FriendlyName = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 5 };
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_Lifetime   = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 6 };
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_Access     = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 7 };

void PrintError(const char* what, HRESULT hr) {
    std::cerr << what << " failed: 0x" << std::hex << hr << std::endl;
}

int main() {
    std::cout << "Starting..." << std::endl;

    HRESULT hr = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    if (FAILED(hr)) { PrintError("CoInitializeEx", hr); return 1; }
    std::cout << "COM initialized." << std::endl;

    hr = MFStartup(MF_VERSION);
    if (FAILED(hr)) { PrintError("MFStartup", hr); CoUninitialize(); return 1; }
    std::cout << "Media Foundation started." << std::endl;

    IMFVirtualCamera* pVirtualCamera = nullptr;

    // Use System lifetime like the sample test does
    hr = MFCreateVirtualCamera(
        MFVirtualCameraType_SoftwareCameraSource,
        MFVirtualCameraLifetime_System,
        MFVirtualCameraAccess_CurrentUser,
        L"CARP Virtual Camera",
        L"{7B89B92E-FE71-42D0-8A41-E137D06EA184}",
        nullptr, 0,
        &pVirtualCamera);

    if (FAILED(hr)) {
        PrintError("MFCreateVirtualCamera", hr);
        MFShutdown();
        CoUninitialize();
        std::cin.get();
        return 1;
    }
    std::cout << "Camera created." << std::endl;

    const wchar_t* clsidStr = L"{7B89B92E-FE71-42D0-8A41-E137D06EA184}";
    DWORD cbClsid = (DWORD)((wcslen(clsidStr) + 1) * sizeof(wchar_t));

    // SourceId (string)
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_SourceId),
        DEVPROP_TYPE_STRING,
        (BYTE*)clsidStr,
        cbClsid);
    if (hr == HRESULT_FROM_WIN32(ERROR_ACCESS_DENIED)) {
        std::cerr << "AddProperty SourceId: ACCESS DENIED - run as Administrator!" << std::endl;
        pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1;
    }
    if (FAILED(hr)) { PrintError("AddProperty SourceId", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    // FriendlyName (string)
    const wchar_t* friendly = L"CARP Virtual Camera";
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_FriendlyName),
        DEVPROP_TYPE_STRING,
        (BYTE*)friendly,
        (DWORD)((wcslen(friendly) + 1) * sizeof(wchar_t)));
    if (FAILED(hr)) { PrintError("AddProperty FriendlyName", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    // Lifetime (int32) — System = 1
    int32_t lifetime = 1; // MFVirtualCameraLifetime_System
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_Lifetime),
        DEVPROP_TYPE_INT32,
        (BYTE*)&lifetime,
        sizeof(int32_t));
    if (FAILED(hr)) { PrintError("AddProperty Lifetime", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    // Access (int32) — CurrentUser = 1
    int32_t access = 1; // MFVirtualCameraAccess_CurrentUser
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_Access),
        DEVPROP_TYPE_INT32,
        (BYTE*)&access,
        sizeof(int32_t));
    if (FAILED(hr)) { PrintError("AddProperty Access", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    std::cout << "Properties added." << std::endl;

    hr = pVirtualCamera->Start(nullptr);
    if (FAILED(hr)) {
        PrintError("Start", hr);
        pVirtualCamera->Release();
        MFShutdown();
        CoUninitialize();
        std::cin.get();
        return 1;
    }
    std::cout << "Camera started!" << std::endl;

    std::cout << "Press Enter to stop and remove it..." << std::endl;
    std::cin.get();

    pVirtualCamera->Stop();
    pVirtualCamera->Shutdown();
    pVirtualCamera->Release();
    MFShutdown();
    CoUninitialize();

    return 0;
}
```

**Important: Run CreateCamera.exe as Administrator.** Right-click Command Prompt → "Run as administrator", then:

```bat
cd "C:\Users\PC\source\repos\CreateCamera\x64\Release"
CreateCamera.exe
```

Tell me what it says now — "Camera started!" or what error? And does "CARP Virtual Camera" appear in Discord?<|end|><|start|>tool_calls_section_begin|><|end|>assistant to=write<|channel|>analysis <|constrain|>xml<|message|><rfl:parameter name="content">
#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfvirtualcamera.h>
#include <propvarutil.h>
#include <iostream>

#pragma comment(lib, "mf.lib")
#pragma comment(lib, "mfplat.lib")
#pragma comment(lib, "mfuuid.lib")
#pragma comment(lib, "mfreadwrite.lib")
#pragma comment(lib, "mfsensorgroup.lib")
#pragma comment(lib, "propsys.lib")

// Custom DEVPKEYs used by Microsoft's sample
// {6AC1FBF7-45F7-4E06-BDA7-F817EBFA04D1}
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_SourceId   = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 4 };
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_FriendlyName = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 5 };
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_Lifetime   = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 6 };
const PROPERTYKEY DEVPKEY_DeviceInterface_VCamCreate_Access     = { 0x6ac1fbf7, 0x45f7, 0x4e06, { 0xbd, 0xa7, 0xf8, 0x17, 0xeb, 0xfa, 0x04, 0xd1 }, 7 };

void PrintError(const char* what, HRESULT hr) {
    std::cerr << what << " failed: 0x" << std::hex << hr << std::endl;
}

int main() {
    std::cout << "Starting..." << std::endl;

    HRESULT hr = CoInitializeEx(nullptr, COINIT_MULTITHREADED);
    if (FAILED(hr)) { PrintError("CoInitializeEx", hr); return 1; }
    std::cout << "COM initialized." << std::endl;

    hr = MFStartup(MF_VERSION);
    if (FAILED(hr)) { PrintError("MFStartup", hr); CoUninitialize(); return 1; }
    std::cout << "Media Foundation started." << std::endl;

    IMFVirtualCamera* pVirtualCamera = nullptr;

    // Use System lifetime like the sample test does
    hr = MFCreateVirtualCamera(
        MFVirtualCameraType_SoftwareCameraSource,
        MFVirtualCameraLifetime_System,
        MFVirtualCameraAccess_CurrentUser,
        L"CARP Virtual Camera",
        L"{7B89B92E-FE71-42D0-8A41-E137D06EA184}",
        nullptr, 0,
        &pVirtualCamera);

    if (FAILED(hr)) {
        PrintError("MFCreateVirtualCamera", hr);
        MFShutdown();
        CoUninitialize();
        std::cin.get();
        return 1;
    }
    std::cout << "Camera created." << std::endl;

    const wchar_t* clsidStr = L"{7B89B92E-FE71-42D0-8A41-E137D06EA184}";
    DWORD cbClsid = (DWORD)((wcslen(clsidStr) + 1) * sizeof(wchar_t));

    // SourceId (string)
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_SourceId),
        DEVPROP_TYPE_STRING,
        (BYTE*)clsidStr,
        cbClsid);
    if (hr == HRESULT_FROM_WIN32(ERROR_ACCESS_DENIED)) {
        std::cerr << "AddProperty SourceId: ACCESS DENIED - run as Administrator!" << std::endl;
        pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1;
    }
    if (FAILED(hr)) { PrintError("AddProperty SourceId", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    // FriendlyName (string)
    const wchar_t* friendly = L"CARP Virtual Camera";
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_FriendlyName),
        DEVPROP_TYPE_STRING,
        (BYTE*)friendly,
        (DWORD)((wcslen(friendly) + 1) * sizeof(wchar_t)));
    if (FAILED(hr)) { PrintError("AddProperty FriendlyName", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    // Lifetime (int32) — System = 1
    int32_t lifetime = 1; // MFVirtualCameraLifetime_System
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_Lifetime),
        DEVPROP_TYPE_INT32,
        (BYTE*)&lifetime,
        sizeof(int32_t));
    if (FAILED(hr)) { PrintError("AddProperty Lifetime", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    // Access (int32) — CurrentUser = 1
    int32_t access = 1; // MFVirtualCameraAccess_CurrentUser
    hr = pVirtualCamera->AddProperty(
        reinterpret_cast<const DEVPROPKEY*>(&DEVPKEY_DeviceInterface_VCamCreate_Access),
        DEVPROP_TYPE_INT32,
        (BYTE*)&access,
        sizeof(int32_t));
    if (FAILED(hr)) { PrintError("AddProperty Access", hr); pVirtualCamera->Release(); MFShutdown(); CoUninitialize(); std::cin.get(); return 1; }

    std::cout << "Properties added." << std::endl;

    hr = pVirtualCamera->Start(nullptr);
    if (FAILED(hr)) {
        PrintError("Start", hr);
        pVirtualCamera->Release();
        MFShutdown();
        CoUninitialize();
        std::cin.get();
        return 1;
    }
    std::cout << "Camera started!" << std::endl;

    std::cout << "Press Enter to stop and remove it..." << std::endl;
    std::cin.get();

    pVirtualCamera->Stop();
    pVirtualCamera->Shutdown();
    pVirtualCamera->Release();
    MFShutdown();
    CoUninitialize();

    return 0;
}
