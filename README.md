# Peripheral Register Reader

Python script to read and display register values from peripherals on Nordic nRF devices using `nrfutil device read`.

## Supported Devices

- **nRF54 Series**: nRF54L15, nRF54L20A (GLOBAL_*_S/GLOBAL_*_NS peripherals)
- **nRF53 Series**: nRF5340 (standard peripheral naming)
- **nRF52 Series**: nRF52840, nRF52833, etc. (standard peripheral naming)

## Features

- **Auto-discovery**: Automatically discovers peripherals from SVD file
- **SVD auto-detection**: If no SVD file specified, automatically uses single .svd file in current directory
- **Multi-device support**: Select specific device with --serial-number when multiple devices are connected
- **Flexible filtering**: Read specific peripherals, filter by pattern, or read all
- **Register filtering**: Filter to read only ENABLE registers with --only_enable
- **Value filtering**: Hide registers with 0x00000000 or 0xFFFFFFFF values (can be shown with --show_00/--show_ff)
- **Security variant filtering**: Automatically filters _NS peripherals when _S variant exists (unless --show_ns is used)
- **Clean output**: Default minimal output shows only registers; use --show_more for verbose headers and summaries
- **Device control**: Halt device before reading with --halt parameter
- **File output**: Save output to timestamped file with --output_to_file
- **High performance**: Bulk memory reads for faster operation
- **Multiple peripherals**: Read multiple peripherals in one run

## Usage

### Basic Usage

```bash
# Auto-detect SVD file and list peripherals (if only one .svd file in current directory)
python read_global_registers.py --list

# List peripherals with specific SVD file
python read_global_registers.py --svd-file nrf54l15_application.svd --list

# Read a specific peripheral
python read_global_registers.py --svd-file nrf54l15_application.svd --peripheral GLOBAL_DPPIC00_S

# Read all peripherals matching a pattern (regex supported)
python read_global_registers.py --svd-file nrf54l15_application.svd --filter TIMER
python read_global_registers.py --svd-file nrf54l15_application.svd --filter "TIMER|EGU"

# Read all peripherals (warning: slow!)
python read_global_registers.py --svd-file nrf54l15_application.svd --all
```

### Multi-Device Support

```bash
# When multiple devices connected, specify device by serial number
python read_global_registers.py --serial-number 1057780939 --filter TIMER

# List connected devices (shown in error message if --serial-number missing)
# The script will automatically detect and display available devices
```

### Output Control

```bash
# Default: Clean output with only register values
python read_global_registers.py --filter DPPIC

# Verbose output with headers and summaries
python read_global_registers.py --filter DPPIC --show_more

# Save output to file (creates file_YYYYMMDD_HHMMSS.txt)
python read_global_registers.py --filter TIMER --output_to_file

# Combine verbose mode with file output
python read_global_registers.py --filter TIMER --show_more --output_to_file
```

### Value Filtering

```bash
# Default: Hide registers with 0x00000000 and 0xFFFFFFFF
python read_global_registers.py --filter DPPIC

# Show registers with 0x00000000 values
python read_global_registers.py --filter DPPIC --show_00

# Show registers with 0xFFFFFFFF values  
python read_global_registers.py --filter DPPIC --show_ff

# Show both zero and all-ones values
python read_global_registers.py --filter DPPIC --show_00 --show_ff
```

### Peripheral Filtering (nRF54 Series)

```bash
# Default: Hide _NS peripherals when _S variant exists
python read_global_registers.py --filter TIMER

# Show both _S and _NS peripherals
python read_global_registers.py --filter TIMER --show_ns
```

### Device Control

```bash
# Halt device before reading registers
python read_global_registers.py --halt --filter TIMER

# Combine with serial number for specific device
python read_global_registers.py --serial-number 1057780939 --halt --filter TIMER
```

### Register-Specific Reading

```bash
# Read only ENABLE registers from all SPIM peripherals
python read_global_registers.py --filter SPIM --only_enable

# Read only ENABLE registers from specific peripheral
python read_global_registers.py --peripheral GLOBAL_SPIM00_S --only_enable
```

## Output Format

### Clean Mode (Default)
Shows only peripheral names and register values:
```
GLOBAL_TIMER00_S:
SUBSCRIBE_CAPTURE[0] (0x50142080) = 0x00000001
SUBSCRIBE_CAPTURE[1] (0x50142084) = 0x00000002

GLOBAL_TIMER10_S:
SUBSCRIBE_START (0x50242000) = 0x00000001
```

### Verbose Mode (--show_more)
Shows headers, summaries, and filtering information:
```
==================================================
Reading peripheral: GLOBAL_TIMER00_S (Base: 0x50142000)
Registers to read: 3
Filtering: --show_00 shows all 0x00000000, --show_ff shows all 0xFFFFFFFF
==================================================

SUBSCRIBE_CAPTURE[0] (0x50142080) = 0x00000001
SUBSCRIBE_CAPTURE[1] (0x50142084) = 0x00000002

Summary for GLOBAL_TIMER00_S: 2 registers, 1 skipped (value 0x00000000 or 0xFFFFFFFF)
```

### File Output (--output_to_file)
Creates a timestamped file: `file_20260414_202326.txt`

## Examples

### Example 1: Quick check of DPPIC channels
```bash
# Clean output, auto-detect SVD
python read_global_registers.py --filter DPPIC
```

### Example 2: Verbose timer configuration
```bash
# Show all details including zero values
python read_global_registers.py --filter TIMER --show_more --show_00
```

### Example 3: Multi-device debugging
```bash
# Read from specific device and save to file
python read_global_registers.py --serial-number 1057780939 --filter TIMER --output_to_file
```

### Example 4: Check which peripherals are enabled
```bash
# Read ENABLE registers only
python read_global_registers.py --filter "SPIM|TIMER|UARTE" --only_enable
```

### Example 5: nRF52840 peripheral check
```bash
# Works with nRF52 series using standard peripheral names
python read_global_registers.py --svd-file nrf52840.svd --filter TIMER --show_more
```

## Requirements

- Python 3.6+
- nrfutil command-line tool (with device commands)
- Nordic nRF device connected via debugger (nRF52, nRF53, or nRF54 series)
- SVD file for your device:
  - Optional: Script auto-detects .svd file in current directory
  - Manual: Specify with --svd-file parameter
  - Location in nRF Connect SDK: `modules/hal/nordic/nrfx/mdk/`
  - Examples: nrf54l15_application.svd, nrf52840.svd, nrf5340_application.svd

## Command-Line Parameters

| Parameter | Description |
|-----------|-------------|
| `--svd-file` | Path to SVD file (auto-detected if only one .svd in current directory) |
| `--list` | List all available peripherals and exit |
| `--peripheral` | Read a specific peripheral by name |
| `--filter` | Filter peripherals by regex pattern |
| `--all` | Read all peripherals (can be slow) |
| `--only_enable` | Read only ENABLE registers |
| `--show_00` | Show registers with value 0x00000000 (hidden by default) |
| `--show_ff` | Show registers with value 0xFFFFFFFF (hidden by default) |
| `--show_ns` | Show _NS peripherals even when _S variant exists (nRF54 only) |
| `--show_more` | Show verbose headers and summaries (clean output is default) |
| `--serial-number` | Select specific device when multiple are connected |
| `--halt` | Halt device before reading registers |
| `--output_to_file` | Save output to file_YYYYMMDD_HHMMSS.txt |

## Notes

- **TASKS registers**: Write-only registers are automatically skipped
- **Value filtering**: Registers with 0x00000000 or 0xFFFFFFFF are hidden by default to reduce noise
- **Security variants** (nRF54): _NS peripherals are filtered when _S variant exists unless --show_ns is used
- **Derived peripherals**: Supports derived peripherals (e.g., GLOBAL_DPPIC10_S derives from GLOBAL_DPPIC00_NS)
- **Performance**: Uses bulk memory reads for fast operation
- **Error handling**: Consolidates duplicate read errors with counts
- **Multi-device**: Auto-detects connected devices and provides helpful error messages with device list
