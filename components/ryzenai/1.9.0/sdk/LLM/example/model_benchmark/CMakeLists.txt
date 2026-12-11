# Copyright (C) 2026 Advanced Micro Devices, Inc. All rights reserved.

# Standalone build of the model_benchmark example installed in LLM/example/model_benchmark. Replaces the
# onnxruntime-genai benchmark/c/CMakeLists.txt, which only builds inside the onnxruntime-genai tree.
cmake_minimum_required(VERSION 3.21)
project(model_benchmark LANGUAGES CXX)

set(OGA_INCLUDE_DIR
    "${CMAKE_CURRENT_SOURCE_DIR}/../../include"
    CACHE PATH "Directory containing ort_genai.h"
)
set(OGA_LIB_DIR
    "${CMAKE_CURRENT_SOURCE_DIR}/../../lib"
    CACHE PATH "Directory containing the onnxruntime-genai import library"
)

find_library(
  OGA_LIBRARY
  NAMES onnxruntime-genai
  PATHS "${OGA_LIB_DIR}"
  NO_DEFAULT_PATH REQUIRED
)

set(model_benchmark_srcs main.cpp options.h options.cpp resource_utils.h)
if(WIN32)
  list(APPEND model_benchmark_srcs windows/resource_utils.cpp)
else()
  list(APPEND model_benchmark_srcs posix/resource_utils.cpp)
endif()

add_executable(model_benchmark ${model_benchmark_srcs})
set_target_properties(model_benchmark PROPERTIES CXX_STANDARD 20 CXX_STANDARD_REQUIRED ON)
target_include_directories(model_benchmark PRIVATE "${CMAKE_CURRENT_SOURCE_DIR}" "${OGA_INCLUDE_DIR}")
target_link_libraries(model_benchmark PRIVATE "${OGA_LIBRARY}")
if(MSVC)
  # ort_genai.h enables its std::span API on __cplusplus, which MSVC only reports correctly with this flag.
  target_compile_options(model_benchmark PRIVATE /Zc:__cplusplus)
endif()
