#!/usr/bin/env python3
"""
Script to read all registers from GLOBAL peripherals using nrfutil.
Parses the SVD file to extract register addresses and reads them via nrfutil device read.
"""

import argparse
import re
import xml.etree.ElementTree as ET
import subprocess
import sys
from pathlib import Path


def discover_global_peripherals(svd_file):
    """
    Scan SVD file and discover all GLOBAL_*_S peripherals that are not derived.
    
    Args:
        svd_file: Path to SVD file
        
    Returns:
        List of peripheral names
    """
    try:
        tree = ET.parse(svd_file)
        root = tree.getroot()
    except Exception as e:
        print(f"Error parsing SVD file: {e}")
        return []
    
    peripherals = []
    
    for p in root.findall('.//peripheral'):
        name_elem = p.find('name')
        if name_elem is not None:
            name = name_elem.text
            # Only include GLOBAL_*_S peripherals
            if name and name.startswith('GLOBAL_') and name.endswith('_S'):
                # Check if it has registers (not derived without overrides)
                derived_from = p.get('derivedFrom')
                registers_elem = p.find('registers')
                
                # Include if it has registers OR if it's derived (we'll get registers from parent)
                if registers_elem is not None or derived_from:
                    peripherals.append(name)
    
    return sorted(set(peripherals))


def parse_svd_peripheral(svd_file, peripheral_name):
    """
    Parse SVD file and extract peripheral information including base address and all registers.
    
    Args:
        svd_file: Path to SVD file
        peripheral_name: Name of peripheral to extract
        
    Returns:
        Dictionary with base_address and list of registers
    """
    try:
        tree = ET.parse(svd_file)
        root = tree.getroot()
    except Exception as e:
        print(f"Error parsing SVD file: {e}")
        return None
    
    # Find the peripheral
    peripheral = None
    for p in root.findall('.//peripheral'):
        name_elem = p.find('name')
        if name_elem is not None and name_elem.text == peripheral_name:
            peripheral = p
            break
    
    if peripheral is None:
        print(f"Peripheral {peripheral_name} not found in SVD file")
        return None
    
    # Get base address
    base_addr_elem = peripheral.find('baseAddress')
    if base_addr_elem is None:
        print(f"Base address not found for {peripheral_name}")
        return None
    
    base_address = int(base_addr_elem.text, 16)
    
    # Check if peripheral is derived from another
    derived_from = peripheral.get('derivedFrom')
    
    registers = []
    
    # If derived, we need to get registers from the parent peripheral
    if derived_from:
        parent_peripheral = None
        for p in root.findall('.//peripheral'):
            name_elem = p.find('name')
            if name_elem is not None and name_elem.text == derived_from:
                parent_peripheral = p
                break
        
        if parent_peripheral is not None:
            registers = extract_registers(parent_peripheral)
    else:
        registers = extract_registers(peripheral)
    
    return {
        'name': peripheral_name,
        'base_address': base_address,
        'derived_from': derived_from,
        'registers': registers
    }


def extract_registers(peripheral_elem):
    """
    Extract all registers from a peripheral element.
    Handles both direct registers and clustered registers.
    
    Args:
        peripheral_elem: XML element for the peripheral
        
    Returns:
        List of register dictionaries with name, offset, and description
    """
    registers = []
    registers_elem = peripheral_elem.find('registers')
    
    if registers_elem is None:
        return registers
    
    # Process direct registers
    for reg in registers_elem.findall('register'):
        reg_info = process_register(reg, "")
        if reg_info:
            registers.extend(reg_info)
    
    # Process clustered registers
    for cluster in registers_elem.findall('cluster'):
        cluster_name = cluster.find('name')
        cluster_offset = cluster.find('addressOffset')
        cluster_dim = cluster.find('dim')
        cluster_dim_inc = cluster.find('dimIncrement')
        
        if cluster_name is not None and cluster_offset is not None:
            base_name = cluster_name.text
            base_offset = int(cluster_offset.text, 16)
            
            # Handle dimensioned clusters
            if cluster_dim is not None and cluster_dim_inc is not None:
                dim = int(cluster_dim.text, 16)
                dim_inc = int(cluster_dim_inc.text, 16)
                
                for i in range(dim):
                    cluster_prefix = base_name.replace('[%s]', f'[{i}]')
                    cluster_base_offset = base_offset + (i * dim_inc)
                    
                    # Process registers within the cluster
                    for reg in cluster.findall('register'):
                        reg_info = process_register(reg, cluster_prefix, cluster_base_offset)
                        if reg_info:
                            registers.extend(reg_info)
            else:
                # Single cluster
                for reg in cluster.findall('register'):
                    reg_info = process_register(reg, base_name + ".", base_offset)
                    if reg_info:
                        registers.extend(reg_info)
    
    return registers


def process_register(reg_elem, prefix="", cluster_offset=0):
    """
    Process a single register element and return register info.
    Handles dimensioned registers.
    
    Args:
        reg_elem: XML element for the register
        prefix: Prefix to add to register name (for clustered registers)
        cluster_offset: Base offset for cluster
        
    Returns:
        List of register dictionaries
    """
    reg_name = reg_elem.find('name')
    reg_offset = reg_elem.find('addressOffset')
    reg_desc = reg_elem.find('description')
    reg_access = reg_elem.find('access')
    reg_dim = reg_elem.find('dim')
    reg_dim_inc = reg_elem.find('dimIncrement')
    
    if reg_name is None or reg_offset is None:
        return None
    
    name = reg_name.text
    offset = int(reg_offset.text, 16) + cluster_offset
    description = reg_desc.text if reg_desc is not None else "No description"
    access = reg_access.text if reg_access is not None else "unknown"
    
    registers = []
    
    # Handle dimensioned registers (arrays)
    if reg_dim is not None and reg_dim_inc is not None:
        dim = int(reg_dim.text, 16)
        dim_inc = int(reg_dim_inc.text, 16)
        
        for i in range(dim):
            reg_name_expanded = name.replace('[%s]', f'[{i}]')
            full_name = f"{prefix}{reg_name_expanded}" if prefix else reg_name_expanded
            reg_offset_final = offset + (i * dim_inc)
            
            registers.append({
                'name': full_name,
                'offset': reg_offset_final,
                'description': description,
                'access': access
            })
    else:
        full_name = f"{prefix}{name}" if prefix else name
        registers.append({
            'name': full_name,
            'offset': offset,
            'description': description,
            'access': access
        })
    
    return registers


def read_register_via_nrfutil(address):
    """
    Read a register using nrfutil device read command.
    
    Args:
        address: Full register address as hex string or int
        
    Returns:
        Tuple of (success, value_or_error)
    """
    if isinstance(address, int):
        address = f"0x{address:08X}"
    
    cmd = ["nrfutil", "device", "read", "--direct", "--address", address]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
        if result.returncode == 0:
            # Parse output to extract the value
            output = result.stdout.strip()
            # Output format is typically: "0xXXXXXXXX: 0xYYYYYYYY"
            if ':' in output:
                value = output.split(':')[1].strip()
                return True, value
            return True, output
        else:
            return False, result.stderr.strip()
    except subprocess.TimeoutExpired:
        return False, "Timeout"
    except Exception as e:
        return False, str(e)


def main():
    """Main function to read GLOBAL peripheral registers."""
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(
        description='Read all registers from GLOBAL peripherals',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --svd-file nrf54l15_application.svd --list
  %(prog)s --svd-file nrf54l15_application.svd --peripheral GLOBAL_DPPIC00_S
  %(prog)s --svd-file nrf54l15_application.svd --filter DPPIC
  %(prog)s --svd-file nrf54l15_application.svd --filter "TIMER|EGU"
  %(prog)s --svd-file nrf54l15_flpr.svd --all
  %(prog)s --svd-file nrf54l15_application.svd --filter SPIM --only_enable
        """
    )
    parser.add_argument(
        '--show_null',
        action='store_true',
        help='Show registers with zero values (by default, zero-value registers are hidden)'
    )
    parser.add_argument(
        '--only_enable',
        action='store_true',
        help='Read only registers named ENABLE (can be combined with peripheral filters)'
    )
    parser.add_argument(
        '--peripheral',
        type=str,
        help='Specific peripheral name to read (e.g., GLOBAL_DPPIC00_S)'
    )
    parser.add_argument(
        '--filter',
        type=str,
        help='Filter peripherals by regex pattern (e.g., "DPPIC" for all DPPIC, "TIMER|EGU" for multiple)'
    )
    parser.add_argument(
        '--all',
        action='store_true',
        help='Read all GLOBAL peripherals (warning: this will be slow!)'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='List all available GLOBAL peripherals and exit'
    )
    parser.add_argument(
        '--svd-file',
        type=str,
        required=True,
        help='Path to SVD file (e.g., path/to/nrf54l15_application.svd)'
    )
    args = parser.parse_args()
    
    # Convert SVD file path to Path object
    svd_file = Path(args.svd_file)
    
    # Handle list command
    if args.list:
        print("Discovering GLOBAL peripherals...")
        peripherals = discover_global_peripherals(svd_file)
        print(f"\nFound {len(peripherals)} GLOBAL_*_S peripherals:\n")
        for p in peripherals:
            print(f"  {p}")
        return 0
    
    # Check if SVD file exists
    if not svd_file.exists():
        print(f"ERROR: SVD file not found: {svd_file}")
        return 1
    
    # Discover all peripherals
    all_peripherals = discover_global_peripherals(svd_file)
    
    if not all_peripherals:
        print("ERROR: No GLOBAL peripherals found in SVD file")
        return 1
    
    # Determine which peripherals to read
    peripherals_to_read = []
    
    if args.peripheral:
        # Read specific peripheral
        if args.peripheral in all_peripherals:
            peripherals_to_read = [args.peripheral]
        else:
            print(f"ERROR: Peripheral '{args.peripheral}' not found")
            print(f"Use --list to see available peripherals")
            return 1
    elif args.filter:
        # Filter peripherals by pattern
        try:
            pattern = re.compile(args.filter, re.IGNORECASE)
            peripherals_to_read = [p for p in all_peripherals if pattern.search(p)]
            if not peripherals_to_read:
                print(f"ERROR: No peripherals match filter '{args.filter}'")
                print(f"Use --list to see available peripherals")
                return 1
        except re.error as e:
            print(f"ERROR: Invalid regex pattern: {e}")
            return 1
    elif args.all:
        # Read all peripherals
        peripherals_to_read = all_peripherals
        print(f"WARNING: Reading all {len(peripherals_to_read)} peripherals may take a long time!")
        print("Press Ctrl+C to abort...\n")
    else:
        # Default: show usage
        parser.print_help()
        print(f"\nHint: Use --list to see all available peripherals")
        print(f"      Use --filter DPPIC to read all DPPIC peripherals")
        return 0
    
    # Process each peripheral
    total_peripherals_processed = 0
    total_success = 0
    total_fail = 0
    total_skipped = 0
    
    for peripheral_name in peripherals_to_read:
        if len(peripherals_to_read) > 1:
            print("\n" + "=" * 80)
        
        print(f"Reading registers from {peripheral_name}")
        print(f"SVD file: {svd_file}")
        print("-" * 80)
        
        # Parse SVD file
        peripheral_info = parse_svd_peripheral(svd_file, peripheral_name)
        
        if peripheral_info is None:
            print(f"ERROR: Could not parse {peripheral_name}")
            continue
        
        total_peripherals_processed += 1
        
        print(f"Peripheral: {peripheral_info['name']}")
        print(f"Base Address: 0x{peripheral_info['base_address']:08X}")
        if peripheral_info['derived_from']:
            print(f"Derived from: {peripheral_info['derived_from']}")
        
        # Filter registers if --only_enable is set
        registers_to_read = peripheral_info['registers']
        if args.only_enable:
            registers_to_read = [reg for reg in registers_to_read if reg['name'] == 'ENABLE']
            print(f"Total ENABLE registers: {len(registers_to_read)}")
        else:
            if args.show_null:
                print(f"Total registers: {len(registers_to_read)} (showing all values)")
            else:
                print(f"Total registers: {len(registers_to_read)} (showing only non-zero values)")
        print("-" * 80)
    
        # Read all registers
        success_count = 0
        fail_count = 0
        skipped_count = 0
        
        for reg in registers_to_read:
            # Skip TASKS_CHG registers
            if 'TASKS_CHG' in reg['name']:
                skipped_count += 1
                continue
                
            full_address = peripheral_info['base_address'] + reg['offset']
            
            # Only try to read readable registers
            if reg['access'] in ['read-only', 'read-write']:
                success, value = read_register_via_nrfutil(full_address)
                if success:
                    # Skip registers with all zeros unless --show_null is set
                    try:
                        # Extract just the hex value (first word before any spaces/pipes)
                        hex_value = value.strip().split()[0]
                        # Remove 0x prefix if present
                        if hex_value.startswith('0x') or hex_value.startswith('0X'):
                            hex_value = hex_value[2:]
                        value_int = int(hex_value, 16)
                        if value_int != 0 or args.show_null:
                            print(f"{reg['name']} (0x{full_address:08X}) Value: {value}")
                        else:
                            skipped_count += 1
                    except (ValueError, IndexError):
                        # If conversion fails, print it anyway
                        print(f"{reg['name']} (0x{full_address:08X}) Value: {value}")
                    success_count += 1
                else:
                    print(f"{reg['name']} (0x{full_address:08X}) ERROR: {value}")
                    fail_count += 1
            elif reg['access'] == 'write-only':
                # Don't print write-only registers, just skip them
                skipped_count += 1
            else:
                # Try to read anyway for unknown access types
                success, value = read_register_via_nrfutil(full_address)
                if success:
                    # Skip registers with all zeros unless --show_null is set
                    try:
                        # Extract just the hex value (first word before any spaces/pipes)
                        hex_value = value.strip().split()[0]
                        # Remove 0x prefix if present
                        if hex_value.startswith('0x') or hex_value.startswith('0X'):
                            hex_value = hex_value[2:]
                        value_int = int(hex_value, 16)
                        if value_int != 0 or args.show_null:
                            print(f"{reg['name']} (0x{full_address:08X}) Value: {value}")
                        else:
                            skipped_count += 1
                    except (ValueError, IndexError):
                        # If conversion fails, print it anyway
                        print(f"{reg['name']} (0x{full_address:08X}) Value: {value}")
                    success_count += 1
                else:
                    print(f"{reg['name']} (0x{full_address:08X}) [read failed: {value}]")
                    fail_count += 1
        
        print("\n" + "=" * 80)
        print(f"Summary: {success_count} registers read successfully, {fail_count} failed, {skipped_count} skipped")
        print("=" * 80)
        
        total_success += success_count
        total_fail += fail_count
        total_skipped += skipped_count
    
    # Print overall summary if multiple peripherals were processed
    if len(peripherals_to_read) > 1:
        print("\n" + "#" * 80)
        print(f"OVERALL SUMMARY ({total_peripherals_processed} peripherals processed)")
        print(f"Total registers read: {total_success}")
        print(f"Total failed: {total_fail}")
        print(f"Total skipped: {total_skipped}")
        print("#" * 80)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
