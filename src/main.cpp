#include "ASGraph.h"
#include <iostream>
#include <string>
#include <fstream>
#include <sstream>
#include <algorithm>
#include <cctype>
#include <cstring>

int main(int argc, char* argv[]) {
    std::cout << "BGP Simulator - Starting..." << std::endl;

    ASGraph graph;

    std::string as_rel_file = "bench/subprefix/CAIDAASGraphCollector_2025.10.15.txt";
    std::string rov_file = "bench/subprefix/rov_asns.csv";
    std::string anns_file = "bench/subprefix/anns.csv";
    std::string output_file = "ribs.csv";
    
    for (int i = 1; i < argc; i++) {
        if (std::strcmp(argv[i], "--relationships") == 0 && i + 1 < argc) {
            as_rel_file = argv[++i];
        } else if (std::strcmp(argv[i], "--announcements") == 0 && i + 1 < argc) {
            anns_file = argv[++i];
        } else if (std::strcmp(argv[i], "--rov-asns") == 0 && i + 1 < argc) {
            rov_file = argv[++i];
        } else if (std::strcmp(argv[i], "--output") == 0 && i + 1 < argc) {
            output_file = argv[++i];
        }
    }

    std::cout << "Loading AS relationships from: " << as_rel_file << std::endl;
    if (!graph.load_from_as_rel2_txt(as_rel_file)) {
        std::cerr << "Failed to load AS relationships!" << std::endl;
        return 1;
    }

    std::cout << "Loaded " << graph.get_all_asns().size() << " ASes" << std::endl;

    std::cout << "Computing propagation ranks..." << std::endl;
    graph.compute_propagation_ranks();

    graph.load_rov_asns(rov_file);

    std::cout << "Seeding announcements from: " << anns_file << std::endl;
    std::ifstream anns(anns_file);
    if (!anns.is_open()) {
        std::cerr << "Failed to open announcements file: " << anns_file << std::endl;
        return 1;
    }

    std::string line;
    std::getline(anns, line);
    
    auto trim = [](std::string& s) {
        s.erase(s.begin(), std::find_if(s.begin(), s.end(), [](unsigned char ch) {
            return !std::isspace(ch);
        }));
        s.erase(std::find_if(s.rbegin(), s.rend(), [](unsigned char ch) {
            return !std::isspace(ch);
        }).base(), s.end());
    };
    
    while (std::getline(anns, line)) {
        if (line.empty() || line.find_first_not_of(" \t\r\n") == std::string::npos) {
            continue;
        }
        
        std::istringstream iss(line);
        std::string asn_str, prefix, rov_str;
        
        if (std::getline(iss, asn_str, ',') && 
            std::getline(iss, prefix, ',') && 
            std::getline(iss, rov_str)) {
            
            trim(asn_str);
            trim(prefix);
            trim(rov_str);
            
            uint32_t asn = std::stoul(asn_str);
            bool rov_invalid = (rov_str == "True" || rov_str == "true");
            
            graph.seed_announcement(asn, prefix, rov_invalid);
        }
    }
    anns.close();

    std::cout << "Propagating announcements..." << std::endl;
    graph.propagate();

    std::cout << "Exporting results to: " << output_file << std::endl;
    graph.dump_csv(output_file);

    std::cout << "BGP Simulator - Complete!" << std::endl;
    return 0;
}
