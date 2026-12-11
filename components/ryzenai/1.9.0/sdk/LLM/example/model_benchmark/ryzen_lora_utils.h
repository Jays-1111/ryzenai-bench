// Copyright (C) 2026 Advanced Micro Devices, Inc. All rights reserved.
//
// RyzenAI LoRA switch for model_benchmark. Resolves LoraCompute from the
// already-loaded EP DLL. AIE2: name is the {name}_prefill.bin prefix.
// Corelib: name selects {name}_corelib.pb.bin.

#pragma once

#include <string>

#if defined(_WIN32)
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#ifdef max
#undef max
#endif
#ifdef min
#undef min
#endif
#endif

namespace benchmark {
namespace ryzen_lora {

inline constexpr const char* kDefaultProviderDll = "onnxruntime_providers_ryzenai.dll";

#if defined(_WIN32)
inline void* GetLoadedSymbol(const std::string& dll_name, const char* symbol) {
  std::wstring dll_name_w(dll_name.begin(), dll_name.end());
  HMODULE module = ::GetModuleHandleW(dll_name_w.c_str());
  if (!module) {
    return nullptr;
  }
  return reinterpret_cast<void*>(::GetProcAddress(module, symbol));
}
#endif

// Call after OgaModel::Create so the provider DLL is loaded.
inline bool ActivateAdapter(
    const std::string& name, const std::string& provider_dll = kDefaultProviderDll) {
#if defined(_WIN32)
  using LoraComputeFunc = void (*)(const char*);
  auto lora_compute = reinterpret_cast<LoraComputeFunc>(
      GetLoadedSymbol(provider_dll, "LoraCompute"));
  if (!lora_compute) {
    return false;
  }
  lora_compute(name.c_str());
  return true;
#else
  (void)name;
  (void)provider_dll;
  return false;
#endif
}

}  // namespace ryzen_lora
}  // namespace benchmark
