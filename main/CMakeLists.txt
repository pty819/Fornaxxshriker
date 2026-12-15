set(audio_sources "i2s_usb_example_main.c" "profile_usb.c")
set(audio_deps esp_driver_i2s esp_driver_gpio usb_device_uac hal esp_timer audio_dsp json nvs_flash acm8816 esp_driver_i2c)
# Only enable the native board when both local vendor profiles are supplied.
if(ACM8816_R42_LEFT OR ACM8816_R42_RIGHT)
    list(APPEND audio_sources "amp_r42.c")
endif()
idf_component_register(SRCS ${audio_sources} PRIV_REQUIRES ${audio_deps})
if(ACM8816_R42_LEFT OR ACM8816_R42_RIGHT)
    if(NOT EXISTS "${ACM8816_R42_LEFT}" OR NOT EXISTS "${ACM8816_R42_RIGHT}")
        message(FATAL_ERROR "Pass both ACM8816_R42_LEFT and ACM8816_R42_RIGHT as absolute paths")
    endif()
    set(generator "${PROJECT_DIR}/components/acm8816/profile_codegen.py")
    add_custom_command(OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/profiles.h"
        COMMAND "${PYTHON}" "${generator}" "${ACM8816_R42_LEFT}" "${ACM8816_R42_RIGHT}" "${CMAKE_CURRENT_BINARY_DIR}"
        DEPENDS "${generator}" "${ACM8816_R42_LEFT}" "${ACM8816_R42_RIGHT}"
        VERBATIM)
    target_sources(${COMPONENT_LIB} PRIVATE "${CMAKE_CURRENT_BINARY_DIR}/profiles.h")
    target_include_directories(${COMPONENT_LIB} PRIVATE "${CMAKE_CURRENT_BINARY_DIR}")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE ACM8816_R42=1)
endif()
