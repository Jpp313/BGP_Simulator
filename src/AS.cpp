#include "AS.h"

AS::AS(uint32_t asn) 
    : asn_(asn), propagation_rank_(-1) {
    policy_ = std::make_unique<BGP>();
}

void AS::add_provider(AS* provider) {
    if (provider) {
        providers_.push_back(provider);
    }
}

void AS::add_customer(AS* customer) {
    if (customer) {
        customers_.push_back(customer);
    }
}

void AS::add_peer(AS* peer) {
    if (peer) {
        peers_.push_back(peer);
    }
}

void AS::send_to_providers() {
    if (!policy_) return;

    for (const std::string& prefix : policy_->get_all_prefixes()) {
        const Announcement* ann = policy_->get_best(prefix);
        if (!ann) continue;

        if (ann->received_from == Relationship::ORIGIN || 
            ann->received_from == Relationship::CUSTOMER) {
            
            Announcement to_send = *ann;
            to_send.received_from = Relationship::CUSTOMER;
            to_send.next_hop_asn = asn_;

            for (AS* provider : providers_) {
                provider->get_policy()->receive(to_send);
            }
        }
    }
}

void AS::send_to_customers() {
    if (!policy_) return;

    for (const std::string& prefix : policy_->get_all_prefixes()) {
        const Announcement* ann = policy_->get_best(prefix);
        if (!ann) continue;

        Announcement to_send = *ann;
        to_send.received_from = Relationship::PROVIDER;
        to_send.next_hop_asn = asn_;

        for (AS* customer : customers_) {
            customer->get_policy()->receive(to_send);
        }
    }
}

void AS::send_to_peers() {
    if (!policy_) return;

    for (const std::string& prefix : policy_->get_all_prefixes()) {
        const Announcement* ann = policy_->get_best(prefix);
        if (!ann) continue;

        if (ann->received_from == Relationship::ORIGIN || 
            ann->received_from == Relationship::CUSTOMER) {
            
            Announcement to_send = *ann;
            to_send.received_from = Relationship::PEER;
            to_send.next_hop_asn = asn_;

            for (AS* peer : peers_) {
                peer->get_policy()->receive(to_send);
            }
        }
    }
}

void AS::seed_announcement(const std::string& prefix, bool rov_invalid) {
    if (!policy_) return;

    std::vector<uint32_t> as_path = {asn_};
    Announcement ann(prefix, as_path, asn_, Relationship::ORIGIN, rov_invalid);
    policy_->seed_announcement(ann);
}

void AS::process() {
    if (policy_) {
        policy_->process(this);
    }
}
