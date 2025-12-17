#pragma once

#include "Announcement.h"
#include <unordered_map>
#include <vector>
#include <string>
#include <memory>

class AS;

class Policy {
public:
    virtual ~Policy() = default;

    virtual void receive(const Announcement& ann) = 0;
    virtual void process(AS* owner) = 0;
    virtual const Announcement* get_best(const std::string& prefix) const = 0;
    virtual std::vector<std::string> get_all_prefixes() const = 0;
    virtual void seed_announcement(const Announcement& ann) = 0;
};

class BGP : public Policy {
protected:
    std::unordered_map<std::string, Announcement> local_rib_;
    std::unordered_map<std::string, std::vector<Announcement>> received_queue_;
    virtual bool is_better(const Announcement& ann1, const Announcement& ann2) const;

public:
    void receive(const Announcement& ann) override;
    void process(AS* owner) override;
    const Announcement* get_best(const std::string& prefix) const override;
    std::vector<std::string> get_all_prefixes() const override;
    void seed_announcement(const Announcement& ann) override;
};

class ROV : public BGP {
protected:
    bool is_better(const Announcement& ann1, const Announcement& ann2) const override;

public:
    void receive(const Announcement& ann) override;
};
