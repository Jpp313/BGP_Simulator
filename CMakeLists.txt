cmake_minimum_required(VERSION 3.14)
project(BGPSimulator VERSION 1.0 LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

# Include directories
include_directories(${PROJECT_SOURCE_DIR}/include)

# Source files
set(SOURCES
    src/Announcement.cpp
    src/Policy.cpp
    src/AS.cpp
    src/ASGraph.cpp
)

# Library
add_library(ASGraphLib ${SOURCES})
target_include_directories(ASGraphLib PUBLIC ${PROJECT_SOURCE_DIR}/include)

# Main executable
add_executable(bgp_simulator src/main.cpp)
target_link_libraries(bgp_simulator ASGraphLib)

# Optional: Add compiler warnings
if(MSVC)
    target_compile_options(ASGraphLib PRIVATE /W4)
else()
    target_compile_options(ASGraphLib PRIVATE -Wall -Wextra -Wpedantic)
endif()

# Custom test targets
add_custom_target(test_subprefix
    COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/build/bgp_simulator 
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/subprefix/CAIDAASGraphCollector_2025.10.15.txt
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/subprefix/rov_asns.csv
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/subprefix/anns.csv
        ${CMAKE_CURRENT_SOURCE_DIR}/ribs.csv
    COMMAND bash ${CMAKE_CURRENT_SOURCE_DIR}/bench/compare_output.sh 
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/subprefix/ribs.csv 
        ${CMAKE_CURRENT_SOURCE_DIR}/ribs.csv
    DEPENDS bgp_simulator
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    COMMENT "Testing subprefix hijacking scenario"
)

add_custom_target(test_prefix
    COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/build/bgp_simulator 
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/prefix/CAIDAASGraphCollector_2025.10.15.txt
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/prefix/rov_asns.csv
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/prefix/anns.csv
        ${CMAKE_CURRENT_SOURCE_DIR}/ribs.csv
    COMMAND bash ${CMAKE_CURRENT_SOURCE_DIR}/bench/compare_output.sh 
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/prefix/ribs.csv 
        ${CMAKE_CURRENT_SOURCE_DIR}/ribs.csv
    DEPENDS bgp_simulator
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    COMMENT "Testing prefix hijacking scenario"
)

add_custom_target(test_many
    COMMAND ${CMAKE_CURRENT_SOURCE_DIR}/build/bgp_simulator 
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/many/CAIDAASGraphCollector_2025.10.15.txt
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/many/rov_asns.csv
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/many/anns.csv
        ${CMAKE_CURRENT_SOURCE_DIR}/ribs.csv
    COMMAND bash ${CMAKE_CURRENT_SOURCE_DIR}/bench/compare_output.sh 
        ${CMAKE_CURRENT_SOURCE_DIR}/bench/many/ribs.csv 
        ${CMAKE_CURRENT_SOURCE_DIR}/ribs.csv
    DEPENDS bgp_simulator
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    COMMENT "Testing many announcements scenario"
)

add_custom_target(test_all
    COMMAND ${CMAKE_COMMAND} --build ${CMAKE_BINARY_DIR} --target test_subprefix
    COMMAND ${CMAKE_COMMAND} --build ${CMAKE_BINARY_DIR} --target test_prefix
    COMMAND ${CMAKE_COMMAND} --build ${CMAKE_BINARY_DIR} --target test_many
    WORKING_DIRECTORY ${CMAKE_CURRENT_SOURCE_DIR}
    COMMENT "Running all tests sequentially"
)

# Optional: GoogleTest integration (if you have tests)
# Uncomment this section if you want to add tests
# include(FetchContent)
# FetchContent_Declare(
#   googletest
#   URL https://github.com/google/googletest/archive/03597a01ee50ed33e9dfd640b249b4be3799d395.zip
# )
# FetchContent_MakeAvailable(googletest)
# 
# enable_testing()
# add_executable(runTests test/test_asgraph.cpp)
# target_link_libraries(runTests ASGraphLib GTest::gtest_main)
# include(GoogleTest)
# gtest_discover_tests(runTests)
