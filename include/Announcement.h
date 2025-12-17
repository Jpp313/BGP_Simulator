#pragma once

#include <string>
#include <vector>
#include <cstdint>

enum class Relationship {
    ORIGIN,
    CUSTOMER,
    PEER,
    PROVIDER
};

class Announcement {
public:
    std::string prefix;
    std::vector<uint32_t> as_path;
    uint32_t next_hop_asn;
    Relationship received_from;
    bool rov_invalid;

    Announcement();
    Announcement(const std::string& prefix, 
                 const std::vector<uint32_t>& as_path,
                 uint32_t next_hop_asn,
                 Relationship received_from,
                 bool rov_invalid = false);

    Announcement(const Announcement& other) = default;
    Announcement& operator=(const Announcement& other) = default;

    std::string as_path_string() const;
};
