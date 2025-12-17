#include "Policy.h"
#include "AS.h"
#include <algorithm>

void BGP::receive(const Announcement& ann) {
    received_queue_[ann.prefix].push_back(ann);
}

void BGP::process(AS* owner) {
    if (!owner) return;

    for (auto& [prefix, candidates] : received_queue_) {
        if (candidates.empty()) continue;

        Announcement best = candidates[0];
        for (size_t i = 1; i < candidates.size(); ++i) {
            if (is_better(candidates[i], best)) {
                best = candidates[i];
            }
        }

        best.as_path.insert(best.as_path.begin(), owner->get_asn());

        auto it = local_rib_.find(prefix);
        if (it == local_rib_.end()) {
            local_rib_[prefix] = best;
        } else {
            if (is_better(best, it->second)) {
                local_rib_[prefix] = best;
            }
        }
    }

    received_queue_.clear();
}

bool BGP::is_better(const Announcement& ann1, const Announcement& ann2) const {
    int rank1 = 0, rank2 = 0;
    switch (ann1.received_from) {
        case Relationship::ORIGIN: rank1 = 3; break;
        case Relationship::CUSTOMER: rank1 = 2; break;
        case Relationship::PEER: rank1 = 1; break;
        case Relationship::PROVIDER: rank1 = 0; break;
    }
    switch (ann2.received_from) {
        case Relationship::ORIGIN: rank2 = 3; break;
        case Relationship::CUSTOMER: rank2 = 2; break;
        case Relationship::PEER: rank2 = 1; break;
        case Relationship::PROVIDER: rank2 = 0; break;
    }

    if (rank1 != rank2) {
        return rank1 > rank2;
    }

    if (ann1.as_path.size() != ann2.as_path.size()) {
        return ann1.as_path.size() < ann2.as_path.size();
    }

    return ann1.next_hop_asn < ann2.next_hop_asn;
}

const Announcement* BGP::get_best(const std::string& prefix) const {
    auto it = local_rib_.find(prefix);
    if (it != local_rib_.end()) {
        return &(it->second);
    }
    return nullptr;
}

std::vector<std::string> BGP::get_all_prefixes() const {
    std::vector<std::string> prefixes;
    prefixes.reserve(local_rib_.size());
    for (const auto& [prefix, ann] : local_rib_) {
        prefixes.push_back(prefix);
    }
    return prefixes;
}

void BGP::seed_announcement(const Announcement& ann) {
    local_rib_[ann.prefix] = ann;
}

void ROV::receive(const Announcement& ann) {
    if (ann.rov_invalid) {
        return;
    }
    BGP::receive(ann);
}

bool ROV::is_better(const Announcement& ann1, const Announcement& ann2) const {
    if (ann1.rov_invalid) return false;
    if (ann2.rov_invalid) return true;
    return BGP::is_better(ann1, ann2);
}
