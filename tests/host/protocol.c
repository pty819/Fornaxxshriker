#include <assert.h>
#include <stdio.h>
#include "profile_usb.c"

static char flash[8192], staged[8192], host_reply[8192];
static char legacy[8192];
static size_t host_used;
static unsigned commits;
static bool commit_fails;
static uint32_t active_rev;

esp_err_t nvs_flash_init(void) { return ESP_OK; }
esp_err_t nvs_open(const char *ns, int mode, nvs_handle_t *handle)
{
    assert(!strcmp(ns, "fornaxx") && mode == NVS_READWRITE);
    *handle = 1;
    return ESP_OK;
}
static esp_err_t copy_saved(const char *saved, void *output, size_t *size)
{
    if (!saved[0]) return ESP_ERR_NVS_NOT_FOUND;
    assert(*size > strlen(saved));
    *size = strlen(saved) + 1;
    memcpy(output, saved, *size);
    return ESP_OK;
}
esp_err_t nvs_get_str(nvs_handle_t h, const char *key, char *output, size_t *size)
{
    assert(h == 1 && !strcmp(key, "profile"));
    return copy_saved(legacy, output, size);
}
esp_err_t nvs_get_blob(nvs_handle_t h, const char *key, void *output, size_t *size)
{
    assert(h == 1 && !strcmp(key, "profile_iir"));
    return copy_saved(flash, output, size);
}
esp_err_t nvs_set_blob(nvs_handle_t h, const char *key, const void *value, size_t size)
{
    assert(h == 1 && !strcmp(key, "profile_iir"));
    assert(size == strlen(value) + 1 && size <= sizeof(staged));
    memcpy(staged, value, size);
    return ESP_OK;
}
esp_err_t nvs_commit(nvs_handle_t h)
{
    assert(h == 1);
    commits++;
    if (commit_fails) return 1;
    strcpy(flash, staged);
    return ESP_OK;
}
int64_t esp_timer_get_time(void) { return 0; }
bool uac_config_port_connected(void) { return true; }
size_t uac_config_port_read(void *buffer, size_t length) { (void)buffer; (void)length; return 0; }
size_t uac_config_port_write(const void *buffer, size_t length)
{
    assert(host_used + length < sizeof(host_reply));
    memcpy(host_reply + host_used, buffer, length);
    host_used += length;
    host_reply[host_used] = 0;
    return length;
}
uint32_t audio_dsp_active_revision(void) { return active_rev; }
uint32_t audio_dsp_sample_rate(void) { return 44100; }
uint32_t audio_dsp_required_rate(void) { return 0; }
int32_t audio_dsp_gain_reduction_centidb(void) { return 250; }
bool audio_dsp_prepare(const dsp_profile_t *profile, uint32_t next)
{
    assert(profile->preamp_db <= 0);
    active_rev = next;
    return true;
}

static cJSON *request(const char *json, bool ok, int id)
{
    host_used = 0;
    strcpy(line, json);
    respond();
    assert(host_reply[host_used-1] == '\n');
    cJSON *result = cJSON_Parse(host_reply);
    assert(result && cJSON_IsTrue(field(result, "ok")) == ok);
    assert(field(result, "id")->valueint == id);
    return result;
}

int main(void)
{
    profile_usb_restore();
    assert(revision == 1 && saved_revision == 0);
    cJSON_Delete(request("{\"id\":1,\"op\":\"apply\",\"profile\":{\"version\":1,\"name\":\"Room\","
                         "\"preamp_db\":-4,\"bypass\":false,\"left\":[],\"right\":[]}}", true, 1));
    assert(revision == 2 && commits == 0);
    cJSON_Delete(request("{\"id\":2,\"op\":\"save\",\"revision\":1}", false, 2));
    assert(commits == 0);
    commit_fails = true;
    cJSON_Delete(request("{\"id\":3,\"op\":\"save\",\"revision\":2}", false, 3));
    assert(saved_revision == 0 && !flash[0]);
    commit_fails = false;
    cJSON_Delete(request("{\"id\":4,\"op\":\"save\",\"revision\":2}", true, 4));
    assert(saved_revision == 2 && commits == 2);
    cJSON_Delete(request("{\"id\":5,\"op\":\"save\",\"revision\":2}", true, 5));
    assert(commits == 2);
    revision = saved_revision = 0;
    memset(current, 0, sizeof(current));
    profile_usb_restore();
    assert(revision == 1 && saved_revision == revision);
    cJSON *status = request("{\"id\":6,\"op\":\"status\"}", true, 6);
    assert(!strcmp(field(field(status, "profile"), "name")->valuestring, "Room"));
    assert(field(field(status, "profile"), "preamp_db")->valueint == -4);
    assert(cJSON_IsTrue(field(status, "dynamics")));
    assert(field(status, "gain_reduction_db")->valuedouble == 2.5);
    cJSON_Delete(status);
    strcpy(legacy, current);
    flash[0] = 0;
    revision = saved_revision = 0;
    profile_usb_restore();
    assert(saved_revision == 1 && !strcmp(current, legacy));

    cJSON *raw = cJSON_Parse("{\"version\":1,\"name\":\"Raw\",\"preamp_db\":0,\"bypass\":false,"
                            "\"left\":[{\"type\":\"raw\",\"enabled\":true,\"design_rate\":48000,"
                            "\"coefficients\":[1,0,0,0,0]}],"
                            "\"right\":[{\"type\":\"linkwitz_riley_high_pass\",\"enabled\":true,"
                            "\"hz\":1000,\"order\":4}]}");
    cJSON *comp = cJSON_Parse("{\"enabled\":true,\"threshold_db\":-18,\"ratio\":4,"
                             "\"attack_ms\":5,\"release_ms\":100,\"makeup_db\":1}");
    cJSON_AddItemToObject(raw, "compressor", comp);
    cJSON_AddItemToObject(raw, "polarity", cJSON_Parse("{\"left\":true,\"right\":false}"));
    dsp_profile_t decoded;
    assert(decode_profile(raw, &decoded));
    assert(decoded.invert[0] && !decoded.invert[1]);
    assert(decoded.compressor.enabled && decoded.compressor.threshold_db == -18 && decoded.compressor.ratio == 4);
    assert(decoded.bands[0][0].type == DSP_RAW && decoded.bands[0][0].design_rate == 48000);
    assert(decoded.bands[1][0].type == DSP_LINKWITZ_RILEY_HIGH_PASS && decoded.bands[1][0].order == 4);
    cJSON_DeleteItemFromObject(cJSON_GetArrayItem(field(raw, "left"), 0), "coefficients");
    assert(!decode_profile(raw, &decoded));
    cJSON_Delete(raw);
    puts("PASS: apply, stale revision, NVS commit failure, save, duplicate save, and restore from simulated flash");
}
