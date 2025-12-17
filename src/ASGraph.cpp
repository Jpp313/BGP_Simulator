#include "ASGraph.h"
#include <fstream>
#include <sstream>
#include <algorithm>
#include <iostream>
#include <queue>

ASGraph::ASGraph() : max_rank_(0) {
}

AS* ASGraph::get_or_create_as(uint32_t asn) {
    auto it = ases_.find(asn);
    if (it != ases_.end()) {
        return it->second.get();
    }
    
    auto as = std::make_unique<AS>(asn);
    AS* ptr = as.get();
    ases_[asn] = std::move(as);
    return ptr;
}

bool ASGraph::load_from_as_rel2_txt(const std::string& filepath) {
    std::ifstream file(filepath);
    if (!file.is_open()) {
        std::cerr << "Failed to open file: " << filepath << std::endl;
        return false;
    }

    std::string line;
    while (std::getline(file, line)) {
        if (line.empty() || line[0] == '#') {
            continue;
        }

        std::istringstream iss(line);
        uint32_t asn1, asn2;
        int relationship;
        char sep1, sep2, sep3;
        std::string source;

        if (iss >> asn1 >> sep1 >> asn2 >> sep2 >> relationship) {
            if (iss >> sep3 >> source) {
            }
            
            AS* as1 = get_or_create_as(asn1);
            AS* as2 = get_or_create_as(asn2);

            if (relationship == -1) {
                as1->add_customer(as2);
                as2->add_provider(as1);
            } else if (relationship == 0) {
                as1->add_peer(as2);
                as2->add_peer(as1);
            }
        }
    }

    file.close();

    if (has_provider_customer_cycle()) {
        std::cerr << "Provider-customer cycle detected in AS graph!" << std::endl;
        return false;
    }

    return true;
}

bool ASGraph::has_provider_customer_cycle() {
    std::unordered_map<uint32_t, int> colors;
    
    for (const auto& [asn, as] : ases_) {
        colors[asn] = 0;
    }

    for (const auto& [asn, as] : ases_) {
        if (colors[asn] == 0) {
            if (dfs_cycle_check(as.get(), colors)) {
                return true;
            }
        }
    }

    return false;
}

bool ASGraph::dfs_cycle_check(AS* current, std::unordered_map<uint32_t, int>& colors) {
    colors[current->get_asn()] = 1;

    for (AS* provider : current->get_providers()) {
        uint32_t provider_asn = provider->get_asn();
        
        if (colors[provider_asn] == 1) {
            return true;
        }
        
        if (colors[provider_asn] == 0) {
            if (dfs_cycle_check(provider, colors)) {
                return true;
            }
        }
    }

    colors[current->get_asn()] = 2;
    return false;
}

void ASGraph::compute_propagation_ranks() {
    for (auto& [asn, as] : ases_) {
        as->set_rank(-1);
    }

    std::queue<AS*> q;
    for (auto& [asn, as] : ases_) {
        if (as->get_customers().empty()) {
            as->set_rank(0);
            q.push(as.get());
        }
    }

    max_rank_ = 0;

    while (!q.empty()) {
        AS* current = q.front();
        q.pop();
        int current_rank = current->get_rank();

        for (AS* provider : current->get_providers()) {
            if (provider->get_rank() < current_rank + 1) {
                provider->set_rank(current_rank + 1);
                max_rank_ = std::max(max_rank_, current_rank + 1);
                q.push(provider);
            }
        }
    }

    propagation_layers_.clear();
    propagation_layers_.resize(max_rank_ + 1);

    for (auto& [asn, as] : ases_) {
        int rank = as->get_rank();
        if (rank >= 0) {
            propagation_layers_[rank].push_back(as.get());
        }
    }
}

AS* ASGraph::get_as(uint32_t asn) {
    auto it = ases_.find(asn);
    if (it != ases_.end()) {
        return it->second.get();
    }
    return nullptr;
}

std::vector<uint32_t> ASGraph::get_all_asns() const {
    std::vector<uint32_t> asns;
    asns.reserve(ases_.size());
    for (const auto& [asn, as] : ases_) {
        asns.push_back(asn);
    }
    return asns;
}

void ASGraph::seed_announcement(uint32_t asn, const std::string& prefix, bool rov_invalid) {
    AS* as = get_as(asn);
    if (as) {
        as->seed_announcement(prefix, rov_invalid);
    }
}

void ASGraph::propagate_up() {
    for (int rank = 0; rank <= max_rank_; ++rank) {
        for (AS* as : propagation_layers_[rank]) {
            as->send_to_providers();
        }

        for (int higher_rank = rank + 1; higher_rank <= max_rank_; ++higher_rank) {
            for (AS* as : propagation_layers_[higher_rank]) {
                as->process();
            }
        }
    }
}

void ASGraph::propagate_across() {
    for (auto& [asn, as] : ases_) {
        as->send_to_peers();
    }

    for (auto& [asn, as] : ases_) {
        as->process();
    }
}

void ASGraph::propagate_down() {
    for (int rank = max_rank_; rank >= 0; --rank) {
        for (AS* as : propagation_layers_[rank]) {
            as->send_to_customers();
        }

        for (int lower_rank = rank - 1; lower_rank >= 0; --lower_rank) {
            for (AS* as : propagation_layers_[lower_rank]) {
                as->process();
            }
        }
    }
}

void ASGraph::propagate() {
    propagate_up();
    propagate_across();
    propagate_down();
}

void ASGraph::dump_csv(const std::string& filepath) const {
    std::ofstream file(filepath);
    if (!file.is_open()) {
        std::cerr << "Failed to open output file: " << filepath << std::endl;
        return;
    }

    file << "asn,prefix,as_path\n";

    std::vector<uint32_t> asns;
    for (const auto& [asn, as] : ases_) {
        asns.push_back(asn);
    }
    std::sort(asns.begin(), asns.end());

    for (uint32_t asn : asns) {
        const AS* as = ases_.at(asn).get();
        if (!as || !as->get_policy()) continue;

        std::vector<std::string> prefixes = as->get_policy()->get_all_prefixes();
        std::sort(prefixes.begin(), prefixes.end());

        for (const std::string& prefix : prefixes) {
            const Announcement* ann = as->get_policy()->get_best(prefix);
            if (ann) {
                file << asn << "," << prefix << ",\"" << ann->as_path_string() << "\"\n";
            }
        }
    }

    file.close();
}

void ASGraph::load_rov_asns(const std::string& filepath) {
    std::ifstream file(filepath);
    if (!file.is_open()) {
        std::cerr << "Warning: Could not open ROV ASNs file: " << filepath << std::endl;
        return;
    }

    std::string line;
    while (std::getline(file, line)) {
        if (line.empty() || line[0] == '#') {
            continue;
        }

        uint32_t asn;
        std::istringstream iss(line);
        if (iss >> asn) {
            AS* as = get_as(asn);
            if (as) {
                as->set_policy(std::make_unique<ROV>());
            }
        }
    }

    file.close();
}
