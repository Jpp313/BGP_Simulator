#include "Announcement.h"
#include <sstream>

Announcement::Announcement() 
    : prefix(""), next_hop_asn(0), received_from(Relationship::ORIGIN), rov_invalid(false) {
}

Announcement::Announcement(const std::string& prefix, 
                           const std::vector<uint32_t>& as_path,
                           uint32_t next_hop_asn,
                           Relationship received_from,
                           bool rov_invalid)
    : prefix(prefix), as_path(as_path), next_hop_asn(next_hop_asn), 
      received_from(received_from), rov_invalid(rov_invalid) {
}

std::string Announcement::as_path_string() const {
    if (as_path.empty()) {
        return "()";
    }

    std::ostringstream oss;
    oss << "(";
    for (size_t i = 0; i < as_path.size(); ++i) {
        oss << as_path[i];
        if (i < as_path.size() - 1) {
            oss << ", ";
        } else if (as_path.size() == 1) {
            oss << ",";
        }
    }
    oss << ")";
    return oss.str();
}
