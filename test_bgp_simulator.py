"""
Pytest test suite for BGP Simulator
Tests the functionality of the BGP simulator including:
- Loading AS relationships
- Announcement propagation
- ROV policy enforcement
- Output generation
"""

import pytest
import subprocess
import os
import csv
from pathlib import Path


class TestBGPSimulator:
    """Test suite for BGP Simulator functionality"""
    
    @pytest.fixture(scope="class")
    def project_root(self):
        """Get the project root directory"""
        return Path(__file__).parent
    
    @pytest.fixture(scope="class")
    def executable_path(self, project_root):
        """Get the path to the BGP simulator executable"""
        # Try with .exe extension first (Windows)
        exe_path_with_ext = project_root / "build" / "bgp_simulator.exe"
        if exe_path_with_ext.exists():
            return exe_path_with_ext
        
        # Try without extension (Linux/Mac or Windows without extension)
        exe_path = project_root / "build" / "bgp_simulator"
        if exe_path.exists():
            return exe_path
        
        pytest.skip(f"Executable not found. Tried {exe_path_with_ext} and {exe_path}. Run 'cmake --build build' first.")
        
        return exe_path
    
    @pytest.fixture(scope="class")
    def bench_data(self, project_root):
        """Provide paths to benchmark data"""
        return {
            'subprefix': {
                'relationships': project_root / 'bench/subprefix/CAIDAASGraphCollector_2025.10.15.txt',
                'announcements': project_root / 'bench/subprefix/anns.csv',
                'rov_asns': project_root / 'bench/subprefix/rov_asns.csv',
                'expected_ribs': project_root / 'bench/subprefix/ribs.csv'
            },
            'prefix': {
                'relationships': project_root / 'bench/prefix/CAIDAASGraphCollector_2025.10.15.txt',
                'announcements': project_root / 'bench/prefix/anns.csv',
                'rov_asns': project_root / 'bench/prefix/rov_asns.csv',
                'expected_ribs': project_root / 'bench/prefix/ribs.csv'
            },
            'many': {
                'relationships': project_root / 'bench/many/CAIDAASGraphCollector_2025.10.15.txt',
                'announcements': project_root / 'bench/many/anns.csv',
                'rov_asns': project_root / 'bench/many/rov_asns.csv',
                'expected_ribs': project_root / 'bench/many/ribs.csv'
            }
        }
    
    def run_simulator(self, executable_path, relationships_file, announcements_file, 
                     rov_file, output_file, timeout=60):
        """
        Helper method to run the BGP simulator
        
        Args:
            executable_path: Path to the simulator executable
            relationships_file: Path to AS relationships file
            announcements_file: Path to announcements CSV
            rov_file: Path to ROV ASNs file
            output_file: Path for output RIBs CSV
            timeout: Timeout in seconds (default 60)
        
        Returns:
            CompletedProcess object with return code and output
        """
        # Convert Windows paths to WSL paths if on Windows
        def to_wsl_path(windows_path):
            """Convert Windows path to WSL path format"""
            path_str = str(windows_path)
            if path_str[1:3] == ':\\':  # Windows absolute path like C:\
                drive = path_str[0].lower()
                rest = path_str[3:].replace('\\', '/')
                return f'/mnt/{drive}/{rest}'
            return path_str.replace('\\', '/')
        
        # Check if we need to use WSL (on Windows with Linux binary)
        if os.name == 'nt':  # Windows
            # Use WSL to run the Linux binary
            wsl_exec = to_wsl_path(executable_path)
            wsl_rel = to_wsl_path(relationships_file)
            wsl_ann = to_wsl_path(announcements_file)
            wsl_rov = to_wsl_path(rov_file)
            wsl_out = to_wsl_path(output_file)
            
            bash_cmd = f'{wsl_exec} --relationships {wsl_rel} --announcements {wsl_ann} --rov-asns {wsl_rov} --output {wsl_out}'
            cmd = ['wsl', 'bash', '-c', bash_cmd]
        else:
            cmd = [
                str(executable_path),
                '--relationships', str(relationships_file),
                '--announcements', str(announcements_file),
                '--rov-asns', str(rov_file),
                '--output', str(output_file)
            ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        return result
    
    def read_csv_as_dict(self, csv_file):
        """
        Read CSV file and return as list of dictionaries
        
        Args:
            csv_file: Path to CSV file
        
        Returns:
            List of dictionaries representing CSV rows
        """
        with open(csv_file, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            return [row for row in reader]
    
    def normalize_ribs_data(self, ribs_data):
        """
        Normalize RIBs data for comparison by stripping whitespace
        and creating a set of tuples
        
        Args:
            ribs_data: List of dictionaries from RIBs CSV
        
        Returns:
            Set of tuples for easy comparison
        """
        normalized = set()
        for row in ribs_data:
            # Create tuple of (asn, prefix, as_path)
            asn = row.get('asn', '').strip()
            prefix = row.get('prefix', '').strip()
            as_path = row.get('as_path', '').strip()
            
            normalized.add((asn, prefix, as_path))
        
        return normalized
    
    def test_executable_exists(self, executable_path):
        """Test that the BGP simulator executable exists"""
        assert executable_path.exists(), f"Executable not found at {executable_path}"
    
    def test_subprefix_hijacking_scenario(self, executable_path, bench_data, tmp_path):
        """Test subprefix hijacking scenario"""
        scenario = bench_data['subprefix']
        output_file = tmp_path / 'ribs_subprefix.csv'
        
        # Run simulator
        result = self.run_simulator(
            executable_path,
            scenario['relationships'],
            scenario['announcements'],
            scenario['rov_asns'],
            output_file
        )
        
        # Check that simulator ran successfully
        assert result.returncode == 0, f"Simulator failed with error: {result.stderr}"
        
        # Check that output file was created
        assert output_file.exists(), "Output RIBs file was not created"
        
        # Read and compare output with expected
        actual_ribs = self.read_csv_as_dict(output_file)
        expected_ribs = self.read_csv_as_dict(scenario['expected_ribs'])
        
        # Normalize data for comparison
        actual_normalized = self.normalize_ribs_data(actual_ribs)
        expected_normalized = self.normalize_ribs_data(expected_ribs)
        
        # Check that data matches
        assert actual_normalized == expected_normalized, \
            f"RIBs output does not match expected for subprefix scenario"
    
    def test_prefix_hijacking_scenario(self, executable_path, bench_data, tmp_path):
        """Test prefix hijacking scenario"""
        scenario = bench_data['prefix']
        output_file = tmp_path / 'ribs_prefix.csv'
        
        # Run simulator
        result = self.run_simulator(
            executable_path,
            scenario['relationships'],
            scenario['announcements'],
            scenario['rov_asns'],
            output_file
        )
        
        # Check that simulator ran successfully
        assert result.returncode == 0, f"Simulator failed with error: {result.stderr}"
        
        # Check that output file was created
        assert output_file.exists(), "Output RIBs file was not created"
        
        # Read and compare output with expected
        actual_ribs = self.read_csv_as_dict(output_file)
        expected_ribs = self.read_csv_as_dict(scenario['expected_ribs'])
        
        # Normalize data for comparison
        actual_normalized = self.normalize_ribs_data(actual_ribs)
        expected_normalized = self.normalize_ribs_data(expected_ribs)
        
        # Check that data matches
        assert actual_normalized == expected_normalized, \
            f"RIBs output does not match expected for prefix scenario"
    
    def test_many_announcements_scenario(self, executable_path, bench_data, tmp_path):
        """Test scenario with many announcements"""
        scenario = bench_data['many']
        output_file = tmp_path / 'ribs_many.csv'
        
        # Run simulator with longer timeout for many announcements
        result = self.run_simulator(
            executable_path,
            scenario['relationships'],
            scenario['announcements'],
            scenario['rov_asns'],
            output_file,
            timeout=180  # 3 minutes for large dataset
        )
        
        # Check that simulator ran successfully
        assert result.returncode == 0, f"Simulator failed with error: {result.stderr}"
        
        # Check that output file was created
        assert output_file.exists(), "Output RIBs file was not created"
        
        # Read and compare output with expected
        actual_ribs = self.read_csv_as_dict(output_file)
        expected_ribs = self.read_csv_as_dict(scenario['expected_ribs'])
        
        # Normalize data for comparison
        actual_normalized = self.normalize_ribs_data(actual_ribs)
        expected_normalized = self.normalize_ribs_data(expected_ribs)
        
        # Check that data matches
        assert actual_normalized == expected_normalized, \
            f"RIBs output does not match expected for many announcements scenario"
    
    def test_output_format(self, executable_path, bench_data, tmp_path):
        """Test that output CSV has correct format and headers"""
        scenario = bench_data['subprefix']
        output_file = tmp_path / 'ribs_format_test.csv'
        
        # Run simulator
        result = self.run_simulator(
            executable_path,
            scenario['relationships'],
            scenario['announcements'],
            scenario['rov_asns'],
            output_file
        )
        
        assert result.returncode == 0, f"Simulator failed: {result.stderr}"
        assert output_file.exists(), "Output file not created"
        
        # Check CSV format
        with open(output_file, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames
            
            # Expected headers
            expected_headers = ['asn', 'prefix', 'as_path']
            
            assert headers == expected_headers, \
                f"CSV headers mismatch. Expected {expected_headers}, got {headers}"
            
            # Check that there's at least some data
            rows = list(reader)
            assert len(rows) > 0, "Output CSV contains no data rows"
    
    def test_missing_input_files(self, executable_path, tmp_path):
        """Test simulator behavior with missing input files"""
        output_file = tmp_path / 'ribs_missing_test.csv'
        
        # Run with non-existent files
        result = self.run_simulator(
            executable_path,
            tmp_path / 'nonexistent_relationships.txt',
            tmp_path / 'nonexistent_announcements.csv',
            tmp_path / 'nonexistent_rov.csv',
            output_file
        )
        
        # Simulator should fail with non-zero return code
        assert result.returncode != 0, \
            "Simulator should fail when input files are missing"
    
    def test_simulator_output_messages(self, executable_path, bench_data, tmp_path):
        """Test that simulator produces expected output messages"""
        scenario = bench_data['subprefix']
        output_file = tmp_path / 'ribs_messages_test.csv'
        
        result = self.run_simulator(
            executable_path,
            scenario['relationships'],
            scenario['announcements'],
            scenario['rov_asns'],
            output_file
        )
        
        # Check for expected output messages
        output = result.stdout + result.stderr
        
        assert 'BGP Simulator - Starting' in output or \
               'Loading AS relationships' in output, \
               "Simulator should print startup message"
        
        assert 'Propagating announcements' in output or \
               'propagate' in output.lower(), \
               "Simulator should indicate propagation is happening"
        
        assert 'Complete' in output or result.returncode == 0, \
               "Simulator should indicate completion"


class TestCycleDetection:
    """Test suite for provider-customer cycle detection"""
    
    @pytest.fixture
    def project_root(self):
        """Get the project root directory"""
        return Path(__file__).parent
    
    @pytest.fixture
    def executable_path(self, project_root):
        """Get the path to the BGP simulator executable"""
        # Try with .exe extension first (Windows)
        exe_path_with_ext = project_root / "build" / "bgp_simulator.exe"
        if exe_path_with_ext.exists():
            return exe_path_with_ext
        
        # Try without extension (Linux/Mac or Windows without extension)
        exe_path = project_root / "build" / "bgp_simulator"
        if exe_path.exists():
            return exe_path
        
        pytest.skip(f"Executable not found. Run 'cmake --build build' first.")
        
        return exe_path
    
    def create_test_files(self, tmp_path, relationships_content, announcements_content="seed_asn,prefix,rov_invalid\n1,1.0.0.0/8,False\n"):
        """Helper to create test input files"""
        rel_file = tmp_path / "test_relationships.txt"
        ann_file = tmp_path / "test_announcements.csv"
        rov_file = tmp_path / "test_rov.csv"
        
        rel_file.write_text(relationships_content)
        ann_file.write_text(announcements_content)
        rov_file.write_text("")  # Empty ROV file
        
        return rel_file, ann_file, rov_file
    
    def run_simulator(self, executable_path, relationships_file, announcements_file, 
                     rov_file, output_file, timeout=30):
        """Helper to run the simulator"""
        # Convert Windows paths to WSL paths if on Windows
        def to_wsl_path(windows_path):
            """Convert Windows path to WSL path format"""
            path_str = str(windows_path)
            if path_str[1:3] == ':\\':  # Windows absolute path like C:\
                drive = path_str[0].lower()
                rest = path_str[3:].replace('\\', '/')
                return f'/mnt/{drive}/{rest}'
            return path_str.replace('\\', '/')
        
        # Check if we need to use WSL (on Windows with Linux binary)
        if os.name == 'nt':  # Windows
            # Use WSL to run the Linux binary
            wsl_exec = to_wsl_path(executable_path)
            wsl_rel = to_wsl_path(relationships_file)
            wsl_ann = to_wsl_path(announcements_file)
            wsl_rov = to_wsl_path(rov_file)
            wsl_out = to_wsl_path(output_file)
            
            bash_cmd = f'{wsl_exec} --relationships {wsl_rel} --announcements {wsl_ann} --rov-asns {wsl_rov} --output {wsl_out}'
            cmd = ['wsl', 'bash', '-c', bash_cmd]
        else:
            cmd = [
                str(executable_path),
                '--relationships', str(relationships_file),
                '--announcements', str(announcements_file),
                '--rov-asns', str(rov_file),
                '--output', str(output_file)
            ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        return result
    
    def test_no_cycle_simple_chain(self, executable_path, tmp_path):
        """Test that a simple provider-customer chain without cycles loads successfully"""
        # AS1 <- AS2 <- AS3 (AS1 is provider of AS2, AS2 is provider of AS3)
        relationships = """# Simple chain without cycle
1|2|-1|test
2|3|-1|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should succeed (no cycle)
        assert result.returncode == 0, f"Simple chain should not have cycle. Error: {result.stderr}"
        assert "cycle" not in result.stderr.lower(), "Should not report cycle for simple chain"
    
    def test_simple_cycle_detection(self, executable_path, tmp_path):
        """Test detection of a simple 2-node cycle"""
        # AS1 <- AS2 and AS2 <- AS1 (both are providers of each other - invalid!)
        relationships = """# Simple 2-node cycle
1|2|-1|test
2|1|-1|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should fail due to cycle
        assert result.returncode != 0, "Should detect cycle in 2-node cycle"
        assert "cycle" in result.stderr.lower() or "cycle" in result.stdout.lower(), \
            "Should report cycle detection"
    
    def test_three_node_cycle_detection(self, executable_path, tmp_path):
        """Test detection of a 3-node cycle"""
        # AS1 <- AS2 <- AS3 <- AS1 (circular provider-customer relationship)
        relationships = """# 3-node cycle
1|2|-1|test
2|3|-1|test
3|1|-1|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should fail due to cycle
        assert result.returncode != 0, "Should detect cycle in 3-node cycle"
        assert "cycle" in result.stderr.lower() or "cycle" in result.stdout.lower(), \
            "Should report cycle detection"
    
    def test_peer_relationships_no_cycle(self, executable_path, tmp_path):
        """Test that peer relationships (no hierarchy) don't create cycles"""
        # AS1 <-> AS2 <-> AS3 (all peers, no provider-customer relationship)
        relationships = """# Peer relationships only
1|2|0|test
2|3|0|test
1|3|0|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should succeed (peers don't create hierarchical cycles)
        assert result.returncode == 0, f"Peer relationships should not create cycle. Error: {result.stderr}"
    
    def test_complex_graph_no_cycle(self, executable_path, tmp_path):
        """Test a complex graph without cycles"""
        # Diamond structure: AS1 is provider of AS2 and AS3, both are providers of AS4
        relationships = """# Diamond structure without cycle
1|2|-1|test
1|3|-1|test
2|4|-1|test
3|4|-1|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should succeed (no cycle despite multiple paths)
        assert result.returncode == 0, f"Diamond structure should not have cycle. Error: {result.stderr}"
    
    def test_complex_cycle_in_large_graph(self, executable_path, tmp_path):
        """Test cycle detection in a larger graph"""
        # Graph with a cycle buried in it:
        # AS1 <- AS2 <- AS3
        #        ^       |
        #        |       v
        #        +---- AS4
        relationships = """# Complex graph with buried cycle
1|2|-1|test
2|3|-1|test
3|4|-1|test
4|2|-1|test
5|1|-1|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should fail due to cycle (AS2 <- AS3 <- AS4 <- AS2)
        assert result.returncode != 0, "Should detect cycle in complex graph"
        assert "cycle" in result.stderr.lower() or "cycle" in result.stdout.lower(), \
            "Should report cycle detection"
    
    def test_mixed_peer_and_provider_no_cycle(self, executable_path, tmp_path):
        """Test graph with mixed peer and provider relationships without cycle"""
        relationships = """# Mixed relationships
1|2|-1|test
2|3|-1|test
1|4|0|test
4|3|0|test
"""
        rel_file, ann_file, rov_file = self.create_test_files(tmp_path, relationships)
        output_file = tmp_path / "output.csv"
        
        result = self.run_simulator(executable_path, rel_file, ann_file, rov_file, output_file)
        
        # Should succeed
        assert result.returncode == 0, f"Mixed relationships without cycle should succeed. Error: {result.stderr}"


class TestDataFiles:
    """Test suite for validating benchmark data files"""
    
    @pytest.fixture(scope="class")
    def project_root(self):
        """Get the project root directory"""
        return Path(__file__).parent
    
    def test_benchmark_files_exist(self, project_root):
        """Test that all required benchmark files exist"""
        scenarios = ['subprefix', 'prefix', 'many']
        files = ['CAIDAASGraphCollector_2025.10.15.txt', 'anns.csv', 
                'rov_asns.csv', 'ribs.csv']
        
        for scenario in scenarios:
            scenario_path = project_root / 'bench' / scenario
            assert scenario_path.exists(), f"Scenario directory {scenario} not found"
            
            for file in files:
                file_path = scenario_path / file
                assert file_path.exists(), \
                    f"Required file {file} not found in {scenario} scenario"
    
    def test_announcements_csv_format(self, project_root):
        """Test that announcements CSV files have correct format"""
        scenarios = ['subprefix', 'prefix', 'many']
        
        for scenario in scenarios:
            anns_file = project_root / 'bench' / scenario / 'anns.csv'
            
            with open(anns_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames
                
                # Check headers
                assert 'seed_asn' in headers, \
                    f"Missing 'seed_asn' header in {scenario}/anns.csv"
                assert 'prefix' in headers, \
                    f"Missing 'prefix' header in {scenario}/anns.csv"
                assert 'rov_invalid' in headers, \
                    f"Missing 'rov_invalid' header in {scenario}/anns.csv"
    
    def test_expected_ribs_format(self, project_root):
        """Test that expected RIBs CSV files have correct format"""
        scenarios = ['subprefix', 'prefix', 'many']
        
        for scenario in scenarios:
            ribs_file = project_root / 'bench' / scenario / 'ribs.csv'
            
            with open(ribs_file, 'r', newline='', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                headers = reader.fieldnames
                
                # Check expected headers
                expected = ['asn', 'prefix', 'as_path']
                assert headers == expected, \
                    f"Headers mismatch in {scenario}/ribs.csv. " \
                    f"Expected {expected}, got {headers}"


if __name__ == "__main__":
    # Allow running tests directly
    pytest.main([__file__, "-v"])
