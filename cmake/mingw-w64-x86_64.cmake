# CMake toolchain for cross-compiling the SNESRecomp port to Windows x64 with MinGW-w64.
#
# Usage:
#   cmake -S . -B build-win64 \
#         -DCMAKE_TOOLCHAIN_FILE=cmake/mingw-w64-x86_64.cmake \
#         -DCMAKE_BUILD_TYPE=Release
#   cmake --build build-win64 -j$(nproc)
#
# Notes:
# - SDL3 is pulled in via FetchContent, so it cross-compiles from source and
#   no prebuilt Windows SDL is needed.
# - The toolchain must be passed on the FIRST cmake configure. Passing it later
#   is ignored and you get a confusing mix of Linux and Windows objects.

set(CMAKE_SYSTEM_NAME Windows)
set(CMAKE_SYSTEM_PROCESSOR x86_64)

set(TOOLCHAIN_PREFIX x86_64-w64-mingw32)

# Locate the cross compiler. Allow an explicit override for unusual layouts.
find_program(CMAKE_C_COMPILER   NAMES ${TOOLCHAIN_PREFIX}-gcc   HINTS /usr/bin)
find_program(CMAKE_CXX_COMPILER NAMES ${TOOLCHAIN_PREFIX}-g++   HINTS /usr/bin)
find_program(CMAKE_RC_COMPILER  NAMES ${TOOLCHAIN_PREFIX}-windres HINTS /usr/bin)
find_program(CMAKE_AR           NAMES ${TOOLCHAIN_PREFIX}-ar    HINTS /usr/bin)
find_program(CMAKE_RANLIB       NAMES ${TOOLCHAIN_PREFIX}-ranlib HINTS /usr/bin)

if(NOT CMAKE_C_COMPILER OR NOT CMAKE_CXX_COMPILER)
  message(FATAL_ERROR
    "MinGW-w64 not found. Install: sudo apt-get install -y mingw-w64 g++-mingw-w64-x86-64")
endif()

set(CMAKE_C_COMPILER   ${CMAKE_C_COMPILER})
set(CMAKE_CXX_COMPILER ${CMAKE_CXX_COMPILER})
set(CMAKE_RC_COMPILER  ${CMAKE_RC_COMPILER})
set(CMAKE_AR           ${CMAKE_AR})
set(CMAKE_RANLIB       ${CMAKE_RANLIB})

set(CMAKE_FIND_ROOT_PATH /usr/${TOOLCHAIN_PREFIX})
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

# A Windows console build, matching the Linux binary's behaviour.
# NOTE: no -municode. The port uses plain `main()` (SDL_MAIN_HANDLED is defined
# in src/main.c), so the CRT must look for `main`, not `wmain`/`wWinMain`.
set(CMAKE_EXE_LINKER_FLAGS_INIT "-static-libgcc -static-libstdc++")
set(CMAKE_C_FLAGS_INIT   "-DWIN32_LEAN_AND_MEAN -DNOMINMAX")
set(CMAKE_CXX_FLAGS_INIT "-DWIN32_LEAN_AND_MEAN -DNOMINMAX")

# Static link the CRT so the player needs no redistributable.
set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")

# FetchContent must not try to build host tools for the target.
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)
