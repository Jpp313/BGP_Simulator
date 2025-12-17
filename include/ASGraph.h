#pragma once

#include "AS.h"
#include <unordered_map>
#include <vector>
#include <memory>
#include <string>
#include <cstdint>

class ASGraph {
private:
    std::unordered_map<uint32_t, std::unique_ptr<AS>> ases_;
    std::vector<std::vector<AS*>> propagation_layers_;
    int max_rank_;

    AS* get_or_create_as(uint32_t asn);
    bool has_provider_customer_cycle();
    bool dfs_cycle_check(AS* current, std::unordered_map<uint32_t, int>& colors);

public:
    ASGraph();
    ~ASGraph() = default;

    bool load_from_as_rel2_txt(const std::string& filepath);
    void compute_propagation_ranks();
    AS* get_as(uint32_t asn);
    std::vector<uint32_t> get_all_asns() const;
    void seed_announcement(uint32_t asn, const std::string& prefix, bool rov_invalid = false);
    void propagate_up();
    void propagate_across();
    void propagate_down();
    void propagate();
    void dump_csv(const std::string& filepath) const;
    void load_rov_asns(const std::string& filepath);
};
