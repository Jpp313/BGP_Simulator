#pragma once

#include "Policy.h"
#include "Announcement.h"
#include <vector>
#include <memory>
#include <cstdint>

class AS {
private:
    uint32_t asn_;
    std::unique_ptr<Policy> policy_;
    int propagation_rank_;

    std::vector<AS*> providers_;
    std::vector<AS*> customers_;
    std::vector<AS*> peers_;

public:
    AS(uint32_t asn);
    ~AS() = default;

    uint32_t get_asn() const { return asn_; }
    int get_rank() const { return propagation_rank_; }
    Policy* get_policy() const { return policy_.get(); }

    const std::vector<AS*>& get_providers() const { return providers_; }
    const std::vector<AS*>& get_customers() const { return customers_; }
    const std::vector<AS*>& get_peers() const { return peers_; }

    void set_rank(int rank) { propagation_rank_ = rank; }
    void set_policy(std::unique_ptr<Policy> policy) { policy_ = std::move(policy); }

    void add_provider(AS* provider);
    void add_customer(AS* customer);
    void add_peer(AS* peer);

    void send_to_providers();
    void send_to_customers();
    void send_to_peers();

    void seed_announcement(const std::string& prefix, bool rov_invalid = false);
    void process();
};
