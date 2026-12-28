# External build configuration only, not a modification to the pinned upstream source.
# Leave GGML's optimized numerical kernels at Release optimization; lower
# optimization for the large application/CLI translation units on bounded RAM.
if(PROJECT_NAME STREQUAL "stable-diffusion")
  function(image_foundry_limit_compilation)
    if(TARGET stable-diffusion)
      target_compile_options(stable-diffusion PRIVATE -O1)
    endif()
    if(TARGET sd-cli)
      target_compile_options(sd-cli PRIVATE -O1)
    endif()
  endfunction()
  cmake_language(DEFER CALL image_foundry_limit_compilation)
endif()
