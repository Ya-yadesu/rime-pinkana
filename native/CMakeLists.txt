cmake_minimum_required(VERSION 3.22)
project(pinkana_mozc LANGUAGES C CXX OBJCXX)

set(CMAKE_CXX_STANDARD 20)
set(BUILD_MOZC_ADDON OFF CACHE BOOL "")
set(ABSL_ENABLE_INSTALL ON CACHE BOOL "")
set(MOZC_CMAKE "" CACHE PATH "fcitx-contrib/fcitx5-mozc checkout")
add_subdirectory("${MOZC_CMAKE}" fcitx EXCLUDE_FROM_ALL)

set(src "${MOZC_CMAKE}/mozc/src")
add_executable(converter_main profile.mm
    "${src}/converter/converter_main.cc"
    "${src}/converter/pos_id_printer.cc"
    "${src}/request/request_test_util.cc")
target_include_directories(converter_main PRIVATE "${src}" "${CMAKE_BINARY_DIR}/fcitx")
target_compile_options(converter_main PRIVATE -funsigned-char)
target_link_libraries(converter_main PRIVATE mozc-static libprotobuf
    absl::flags_parse absl::log_flags "-framework Foundation" "-framework Security")
