#include "profile_usb.h"

#include <math.h>
#include <string.h>
#include "audio_dsp.h"
#include "cJSON.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "nvs_flash.h"
#include "usb_device_uac.h"

enum { LINE_MAX_BYTES = 8192, PROFILE_VERSION = 1 };
static const char *TAG = "profile";
static const char default_profile[] =
    "{\"version\":1,\"name\":\"Flat\",\"bypass\":true,\"preamp_db\":0,\"left\":[],\"right\":[]}";
static const char *filter_types[] = {
    "peak", "low_shelf", "high_shelf", "low_pass", "high_pass",
    "notch", "band_pass", "all_pass",
    "butterworth_low_pass", "butterworth_high_pass",
    "linkwitz_riley_low_pass", "linkwitz_riley_high_pass", "raw",
};
_Static_assert(sizeof(filter_types) / sizeof(filter_types[0]) == DSP_RAW + 1, "IIR type table");
static const char profile_key[] = "profile_iir";
static char current[LINE_MAX_BYTES], line[LINE_MAX_BYTES];
static uint32_t revision, saved_revision;
static nvs_handle_t storage;
static bool storage_available;

static cJSON *field(const cJSON *object, const char *key)
{
    return cJSON_GetObjectItemCaseSensitive(object, key);
}

static bool decode_dynamics(const cJSON *object, dsp_profile_t *profile)
{
    const cJSON *polarity = field(object, "polarity");
    if (polarity && !cJSON_IsNull(polarity)) {
        const cJSON *left = field(polarity, "left"), *right = field(polarity, "right");
        if (!cJSON_IsBool(left) || !cJSON_IsBool(right)) {
            return false;
        }
        profile->invert[0] = cJSON_IsTrue(left);
        profile->invert[1] = cJSON_IsTrue(right);
    }

    const cJSON *comp = field(object, "compressor");
    if (!comp || cJSON_IsNull(comp)) {
        return true;
    }
    const cJSON *enabled = field(comp, "enabled"), *threshold = field(comp, "threshold_db");
    const cJSON *ratio = field(comp, "ratio"), *attack = field(comp, "attack_ms");
    const cJSON *release = field(comp, "release_ms"), *makeup = field(comp, "makeup_db");
    if (!cJSON_IsBool(enabled) || !cJSON_IsNumber(threshold) || !cJSON_IsNumber(ratio) ||
            !cJSON_IsNumber(attack) || !cJSON_IsNumber(release) || !cJSON_IsNumber(makeup)) {
        return false;
    }
    profile->compressor = (dsp_compressor_t){
        .enabled = cJSON_IsTrue(enabled), .threshold_db = threshold->valuedouble,
        .ratio = ratio->valuedouble, .attack_ms = attack->valuedouble,
        .release_ms = release->valuedouble, .makeup_db = makeup->valuedouble,
    };
    return true;
}

static bool decode_profile(const cJSON *object, dsp_profile_t *profile)
{
    const cJSON *name = field(object, "name");
    const cJSON *version = field(object, "version");
    const cJSON *bypass = field(object, "bypass");
    const cJSON *preamp = field(object, "preamp_db");
    if (!cJSON_IsObject(object) || !cJSON_IsNumber(version) || version->valuedouble != PROFILE_VERSION ||
            !cJSON_IsString(name) || !name->valuestring[0] || strlen(name->valuestring) > 96 ||
            !cJSON_IsBool(bypass) || !cJSON_IsNumber(preamp)) {
        return false;
    }
    *profile = (dsp_profile_t){.bypass = cJSON_IsTrue(bypass), .preamp_db = preamp->valuedouble};
    if (!decode_dynamics(object, profile)) {
        return false;
    }
    const char *channels[] = {"left", "right"};
    for (size_t ch = 0; ch < DSP_CHANNELS; ch++) {
        const cJSON *array = field(object, channels[ch]);
        if (!cJSON_IsArray(array) || cJSON_GetArraySize(array) > DSP_BANDS) {
            return false;
        }
        const cJSON *band;
        cJSON_ArrayForEach(band, array) {
            const cJSON *type = field(band, "type"), *hz = field(band, "hz"), *q = field(band, "q");
            const cJSON *db = field(band, "db"), *enabled = field(band, "enabled");
            if (!cJSON_IsString(type) || !cJSON_IsBool(enabled)) {
                return false;
            }
            size_t kind = 0;
            while (kind < sizeof(filter_types) / sizeof(filter_types[0]) &&
                   strcmp(type->valuestring, filter_types[kind])) {
                kind++;
            }
            if (kind == sizeof(filter_types) / sizeof(filter_types[0])) {
                return false;
            }
            dsp_band_t *entry = &profile->bands[ch][profile->count[ch]++];
            entry->type = kind;
            entry->enabled = cJSON_IsTrue(enabled);
            if (kind == DSP_RAW) {
                const cJSON *rate = field(band, "design_rate");
                const cJSON *coefficients = field(band, "coefficients");
                if (!cJSON_IsNumber(rate) || !isfinite(rate->valuedouble) ||
                        rate->valuedouble < 1 || rate->valuedouble > UINT32_MAX ||
                        floor(rate->valuedouble) != rate->valuedouble ||
                        !cJSON_IsArray(coefficients) || cJSON_GetArraySize(coefficients) != 5) {
                    return false;
                }
                entry->design_rate = rate->valuedouble;
                for (int i = 0; i < 5; i++) {
                    const cJSON *v = cJSON_GetArrayItem(coefficients, i);
                    if (!cJSON_IsNumber(v)) {
                        return false;
                    }
                    entry->coefficients[i] = v->valuedouble;
                }
                continue;
            }
            if (!cJSON_IsNumber(hz)) {
                return false;
            }
            entry->hz = hz->valuedouble;
            if (kind >= DSP_BUTTERWORTH_LOW_PASS) {
                const cJSON *order = field(band, "order");
                if (!cJSON_IsNumber(order) || !isfinite(order->valuedouble) ||
                        order->valuedouble < 1 || order->valuedouble > 8 ||
                        floor(order->valuedouble) != order->valuedouble) {
                    return false;
                }
                entry->order = order->valuedouble;
            } else {
                if (!cJSON_IsNumber(q) || !cJSON_IsNumber(db)) {
                    return false;
                }
                entry->q = q->valuedouble;
                entry->db = db->valuedouble;
            }
        }
    }
    return true;
}

static bool stage_profile(const cJSON *object)
{
    static dsp_profile_t profile;
    if (!decode_profile(object, &profile)) {
        return false;
    }
    char *json = cJSON_PrintUnformatted(object);
    if (!json) {
        return false;
    }
    const bool ok = strlen(json) < sizeof(current) - 512 && audio_dsp_prepare(&profile, revision + 1);
    if (ok) {
        strcpy(current, json);
        revision++;
    }
    cJSON_free(json);
    return ok;
}

void profile_usb_restore(void)
{
    esp_err_t err = nvs_flash_init();
    if (err == ESP_OK) {
        err = nvs_open("fornaxx", NVS_READWRITE, &storage);
    }
    storage_available = err == ESP_OK;
    if (!storage_available) {
        ESP_LOGW(TAG, "DSP profile storage unavailable: %s", esp_err_to_name(err));
    }
    if (storage_available) {
        size_t size = sizeof(line);
        err = nvs_get_blob(storage, profile_key, line, &size);
        if (err == ESP_ERR_NVS_NOT_FOUND) {
            size = sizeof(line);
            err = nvs_get_str(storage, "profile", line, &size);
        }
        if (err == ESP_OK) {
            cJSON *saved = size > 0 && line[size - 1] == '\0' ?
                           cJSON_ParseWithOpts(line, NULL, true) : NULL;
            const bool ok = stage_profile(saved);
            cJSON_Delete(saved);
            if (ok) {
                saved_revision = revision;
                ESP_LOGI(TAG, "Restored saved DSP profile");
                return;
            }
            ESP_LOGW(TAG, "Saved profile rejected; starting in bypass");
        }
    }
    cJSON *flat = cJSON_Parse(default_profile);
    const bool ok = stage_profile(flat);
    cJSON_Delete(flat);
    if (!ok) {
        strcpy(current, default_profile);
    }
}

static const char *run_command(const cJSON *request)
{
    const cJSON *op = field(request, "op");
    if (!cJSON_IsString(op)) {
        return "missing operation";
    }
    if (!strcmp(op->valuestring, "status")) {
        return NULL;
    }
    if (!strcmp(op->valuestring, "apply")) {
        return stage_profile(field(request, "profile")) ? NULL : "invalid profile or unstable filter";
    }
    if (!strcmp(op->valuestring, "save")) {
        const cJSON *expected = field(request, "revision");
        if (!cJSON_IsNumber(expected) || expected->valuedouble != revision) {
            return "profile changed; refresh before saving";
        }
        if (!storage_available) {
            return "profile storage unavailable";
        }
        if (saved_revision != revision) {
            if (nvs_set_blob(storage, profile_key, current, strlen(current) + 1) != ESP_OK || nvs_commit(storage) != ESP_OK) {
                return "flash save failed";
            }
            saved_revision = revision;
        }
        return NULL;
    }
    return "unknown operation";
}

static void send_bytes(const char *data, size_t length)
{
    const int64_t end = esp_timer_get_time() + 600000;
    while (length && uac_config_port_connected() && esp_timer_get_time() < end) {
        const size_t sent = uac_config_port_write(data, length);
        data += sent;
        length -= sent;
        if (!sent) {
            vTaskDelay(1);
        }
    }
}

static void respond(void)
{
    cJSON *request = cJSON_ParseWithOpts(line, NULL, true);
    const cJSON *id = field(request, "id");
    if (!cJSON_IsNumber(id) || id->valuedouble < 1 || id->valuedouble > UINT32_MAX ||
            floor(id->valuedouble) != id->valuedouble) {
        cJSON_Delete(request);
        return;
    }
    cJSON *reply = cJSON_CreateObject();
    if (!reply) {
        cJSON_Delete(request);
        return;
    }
    const char *error = run_command(request);
    cJSON_AddNumberToObject(reply, "id", id->valuedouble);
    cJSON_AddBoolToObject(reply, "ok", !error);
    cJSON_AddStringToObject(reply, "device", "Fornaxxshriker");
    cJSON_AddNumberToObject(reply, "protocol", 1);
    if (error) {
        cJSON_AddStringToObject(reply, "error", error);
    } else {
        cJSON_AddNumberToObject(reply, "revision", revision);
        cJSON_AddNumberToObject(reply, "active_revision", audio_dsp_active_revision());
        cJSON_AddNumberToObject(reply, "saved_revision", saved_revision);
        cJSON_AddNumberToObject(reply, "sample_rate", audio_dsp_sample_rate());
        cJSON_AddNumberToObject(reply, "required_sample_rate", audio_dsp_required_rate());
        cJSON_AddNumberToObject(reply, "iir_design", 2);
        cJSON_AddBoolToObject(reply, "dynamics", true);
        cJSON_AddNumberToObject(reply, "gain_reduction_db", audio_dsp_gain_reduction_centidb() / 100.0);
        cJSON_AddBoolToObject(reply, "storage_available", storage_available);
        cJSON_AddRawToObject(reply, "profile", current);
    }
    char *json = cJSON_PrintUnformatted(reply);
    if (json) {
        send_bytes(json, strlen(json));
        send_bytes("\n", 1);
        cJSON_free(json);
    }
    cJSON_Delete(reply);
    cJSON_Delete(request);
}

static void profile_task(void *arg)
{
    size_t used = 0;
    bool overflow = false;
    while (true) {
        if (!uac_config_port_connected()) {
            used = 0;
            overflow = false;
            vTaskDelay(1);
            continue;
        }
        uint8_t bytes[128];
        const size_t count = uac_config_port_read(bytes, sizeof(bytes));
        for (size_t i = 0; i < count; i++) {
            const uint8_t byte = bytes[i];
            if (byte == '\n') {
                if (!overflow && used) {
                    line[used] = '\0';
                    respond();
                }
                used = 0;
                overflow = false;
            } else if (!overflow) {
                if (byte == 0 || used == sizeof(line) - 1) {
                    overflow = true;
                } else {
                    line[used++] = byte;
                }
            }
        }
        if (!count) {
            vTaskDelay(1);
        }
    }
}

esp_err_t profile_usb_start(void)
{
    return xTaskCreate(profile_task, "usb_profile", 12288, NULL, 3, NULL) == pdPASS ?
           ESP_OK : ESP_ERR_NO_MEM;
}
