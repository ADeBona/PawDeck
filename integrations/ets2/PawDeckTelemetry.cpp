// PawDeck. SCS Telemetry SDK 1.17, Windows x64.
// Bits 0 to 7 hold switch values. Bits 8 to 15 mark valid samples.
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include "scssdk_telemetry.h"
#include "common/scssdk_telemetry_truck_common_channels.h"

// MSVC requires the definitions to match the SDK declarations exactly.
#ifdef _MSC_VER
#pragma comment(linker, "/EXPORT:scs_telemetry_init")
#pragma comment(linker, "/EXPORT:scs_telemetry_shutdown")
#define PAW_EXPORT
#else
#define PAW_EXPORT extern "C" __declspec(dllexport)
#endif

static HANDLE mapping;
static volatile LONG *shared;
static LONG state;
static LONG bits[] = {1, 2, 4, 8, 16, 32, 64, 128};
static const char *names[] = {
    SCS_TELEMETRY_TRUCK_CHANNEL_light_parking,
    SCS_TELEMETRY_TRUCK_CHANNEL_light_low_beam,
    SCS_TELEMETRY_TRUCK_CHANNEL_light_high_beam,
    SCS_TELEMETRY_TRUCK_CHANNEL_engine_enabled,
    SCS_TELEMETRY_TRUCK_CHANNEL_wipers,
    SCS_TELEMETRY_TRUCK_CHANNEL_parking_brake,
    SCS_TELEMETRY_TRUCK_CHANNEL_light_beacon,
    SCS_TELEMETRY_TRUCK_CHANNEL_hazard_warning
};

static SCSAPI_VOID changed(scs_string_t, scs_u32_t, const scs_value_t *value, scs_context_t ctx) {
    if (!shared) return;
    const LONG bit = *static_cast<const LONG *>(ctx);
    state &= ~(bit | (bit << 8));
    if (value && value->type == SCS_VALUE_TYPE_bool) {
        state |= bit << 8;
        if (value->value_bool.value) state |= bit;
    }
    InterlockedExchange(shared, state);
}

PAW_EXPORT SCSAPI_VOID scs_telemetry_shutdown() {
    if (shared) {
        InterlockedExchange(shared, 0);
        UnmapViewOfFile(const_cast<LONG *>(shared));
        shared = nullptr;
    }
    if (mapping) CloseHandle(mapping);
    mapping = nullptr;
    state = 0;
}

PAW_EXPORT SCSAPI_RESULT scs_telemetry_init(
    scs_u32_t version, const scs_telemetry_init_params_t *params) {
    if (version != SCS_TELEMETRY_VERSION_1_00 && version != SCS_TELEMETRY_VERSION_1_01)
        return SCS_RESULT_unsupported;
    if (!params) return SCS_RESULT_invalid_parameter;
    auto api = static_cast<const scs_telemetry_init_params_v100_t *>(params);
    if (!api->register_for_channel) return SCS_RESULT_invalid_parameter;
    scs_telemetry_shutdown();
    char name[] = "Local\\PawDeck.Lights.v1.00000000";
    DWORD pid = GetCurrentProcessId();
    for (unsigned i=0; i<8; ++i, pid>>=4)
        name[sizeof(name)-2-i] = "0123456789abcdef"[pid & 15];
    mapping = CreateFileMappingA(INVALID_HANDLE_VALUE, nullptr, PAGE_READWRITE, 0, sizeof(LONG), name);
    if (!mapping) return SCS_RESULT_generic_error;
    shared = static_cast<volatile LONG *>(MapViewOfFile(mapping, FILE_MAP_WRITE, 0, 0, sizeof(LONG)));
    if (!shared) {
        scs_telemetry_shutdown();
        return SCS_RESULT_generic_error;
    }
    InterlockedExchange(shared, 0);
    for (int i=0; i<8; ++i) {
        const auto result = api->register_for_channel(
            names[i], SCS_U32_NIL, SCS_VALUE_TYPE_bool, SCS_TELEMETRY_CHANNEL_FLAG_no_value,
            changed, &bits[i]);
        if (result == SCS_RESULT_not_found || result == SCS_RESULT_unsupported_type) continue;
        if (result != SCS_RESULT_ok) {
            if (api->unregister_from_channel)
                while (i > 0) api->unregister_from_channel(names[--i], SCS_U32_NIL, SCS_VALUE_TYPE_bool);
            scs_telemetry_shutdown();
            return result;
        }
    }
    if (api->common.log) api->common.log(SCS_LOG_TYPE_message, "PawDeck - truck controls ready");
    return SCS_RESULT_ok;
}
