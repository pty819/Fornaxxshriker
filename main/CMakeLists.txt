idf_component_register(SRCS "i2s_usb_example_main.c" "profile_usb.c"
                       PRIV_REQUIRES esp_driver_i2s esp_driver_gpio usb_device_uac hal esp_timer audio_dsp json nvs_flash)
